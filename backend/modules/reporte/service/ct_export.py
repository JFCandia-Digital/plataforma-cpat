"""Consolidado de transacciones (CT): filtro de tipo + export por streaming.

El SPA envía «Municipios»; el SQL y el legado usan «Municipalidad».
f_transacciones de todo el catálogo no cabe en fetchall()+pandas dentro de 512Mi.
"""

from __future__ import annotations

import csv
import logging
import os
from decimal import Decimal
from datetime import date, datetime
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

logger = logging.getLogger(__name__)

MUNICIPALITY_FILTERS = frozenset({"municipalidad", "municipios", "municipio"})
HEAVY_ACRONYMS = frozenset({"CT", "CAPF", "INST", "CAPFZ"})
STREAM_ITERSIZE = 1500
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def is_municipality_filter(value) -> bool:
    return str(value or "").strip().lower() in MUNICIPALITY_FILTERS


def is_central_filter(value) -> bool:
    return str(value or "").strip().lower() in {"nivel central", "central"}


def report_job_timeout(acronym, report_id=None) -> int:
    heavy = str(acronym or "").upper() in HEAVY_ACRONYMS or report_id == 7
    if heavy:
        return int(os.getenv("REPORT_JOB_TIMEOUT_HEAVY", "3600"))
    return int(os.getenv("REPORT_JOB_TIMEOUT", "1800"))


def safe_job_error(job) -> Optional[str]:
    if job is None:
        return "No se encontró el trabajo."
    info = getattr(job, "exc_info", None)
    if not info:
        return (
            "El worker interrumpió el reporte (memoria insuficiente o reinicio). "
            "Reintente; si persiste, avise a plataforma."
        )
    text = str(info)
    lower = text.lower()
    if "memoryerror" in lower or "killed" in lower or "workerlost" in lower:
        return "El worker se quedó sin memoria generando el reporte."
    if "jobtimeoutexception" in lower or "jobtimeout" in lower:
        return "El reporte tardó más del tiempo máximo permitido."
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not lines:
        return "El reporte falló."
    return lines[-1][:240]


def _cell(value):
    if value is None:
        return None
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def _csv_cell(value):
    """CSV no tiene tipo de celda: se antepone una comilla a lo que una planilla leería como fórmula.
    En XLSX no hace falta: el Workbook se crea con strings_to_formulas=False."""
    value = _cell(value)
    if isinstance(value, str) and value.lstrip().startswith(_FORMULA_PREFIXES):
        return f"'{value}"
    return value


def headers_and_keys(
    column_order: Dict[str, str],
    administrador: bool,
    drop_admin: Sequence[str],
    drop_general: Sequence[str],
) -> Tuple[List[str], List[str]]:
    drop_admin_set = {str(x) for x in drop_admin}
    drop_general_set = {str(x) for x in drop_general}
    keys: List[str] = []
    headers: List[str] = []
    for key, title in column_order.items():
        if administrador and (key in drop_admin_set or title in drop_admin_set):
            continue
        if not administrador and title in drop_general_set:
            continue
        keys.append(key)
        headers.append(title)
    return headers, keys


def ct_sql_params(year, municipal: bool, oae_id, administrador: bool) -> Tuple[int, int, int]:
    year_i = int(year)
    if administrador:
        return (1 if municipal else 0, 0, year_i)
    return (0, int(oae_id or 0), year_i)


def _close_named_cursor(cur) -> None:
    if cur is None:
        return
    try:
        cur.close()
    except Exception:
        # commit o rollback ya destruyeron el cursor con nombre.
        return


def iter_ct_rows(year, municipal: bool, oae_id, administrador: bool) -> Iterable[dict]:
    import psycopg2.extras
    from backend.shared.db_connector.connector import DbConnector

    params = ct_sql_params(year, municipal, oae_id, administrador)
    db = DbConnector()
    with db as wrapper:
        conn = wrapper.connection
        old_ac = conn.autocommit
        cur = None
        conn.autocommit = False
        try:
            cur = conn.cursor(
                name="ct_stream",
                cursor_factory=psycopg2.extras.RealDictCursor,
            )
            cur.itersize = STREAM_ITERSIZE
            cur.execute("SELECT * from cpat.f_transacciones(%s, %s, %s)", params)
            for row in cur:
                yield dict(row)
            # El commit invalida el cursor con nombre. Cerrarlo después
            # lanza "named cursor isn't valid anymore" y ensucia el log.
            _close_named_cursor(cur)
            cur = None
            conn.commit()
        except Exception:
            try:
                conn.rollback()
            except Exception:
                logger.exception("rollback CT stream")
            raise
        finally:
            _close_named_cursor(cur)
            try:
                conn.autocommit = old_ac
            except Exception:
                logger.exception("restore autocommit CT")


def write_ct_report(
    output_path: str,
    file_format: str,
    year,
    municipal: bool,
    oae_id,
    administrador: bool,
    column_order: Dict[str, str],
    drop_admin: Sequence[str],
    drop_general: Sequence[str],
    rows: Optional[Iterable[dict]] = None,
) -> int:
    headers, keys = headers_and_keys(column_order, administrador, drop_admin, drop_general)
    source = rows if rows is not None else iter_ct_rows(year, municipal, oae_id, administrador)
    fmt = str(file_format or "xlsx").lower()
    if fmt == "csv":
        return _write_csv(output_path, headers, keys, source)
    return _write_xlsx(output_path, headers, keys, source)


def _write_csv(path, headers, keys, rows) -> int:
    count = 0
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(headers)
        for row in rows:
            writer.writerow([_csv_cell(row.get(key)) for key in keys])
            count += 1
    logger.info("CT csv filas=%s path=%s", count, path)
    return count


def _write_xlsx(path, headers, keys, rows) -> int:
    import xlsxwriter

    workbook = xlsxwriter.Workbook(
        path,
        {
            "constant_memory": True,
            "strings_to_formulas": False,
            "strings_to_urls": False,
        },
    )
    sheet = workbook.add_worksheet("Transacciones")
    for col, title in enumerate(headers):
        sheet.write(0, col, title)
    count = 0
    try:
        for row in rows:
            count += 1
            for col, key in enumerate(keys):
                sheet.write(count, col, _cell(row.get(key)))
    finally:
        workbook.close()
    logger.info("CT xlsx filas=%s path=%s", count, path)
    return count
