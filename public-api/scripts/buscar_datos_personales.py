"""Busca RUT, correos y teléfonos chilenos en los textos que publica la API (cpat.v_registros).

Recorre las columnas de texto de la vista y el texto dentro de las columnas json y jsonb. Informa cuántos valores calzan
por columna y unos pocos ejemplos **enmascarados** (con el `id` del registro para revisarlos); nunca imprime un
valor completo.

Solo lectura: se conecta con el rol de la API (`PUBLIC_API_DB_*` del `.env` de la raíz o del entorno) y con
`default_transaction_read_only=on`. Uso: `uv run python scripts/buscar_datos_personales.py`.

Si encuentra datos personales, publicar queda pendiente de una decisión: enmascararlos en la vista o excluir el campo.
"""

import os
import re
import sys
from collections import defaultdict
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import psycopg

ENV_RAIZ = Path(__file__).resolve().parents[2] / ".env"
HOST_POR_DEFECTO = "127.0.0.1"
EJEMPLOS_POR_COLUMNA = 3

PATRONES = {
    "rut": re.compile(r"\b\d{1,2}\.?\d{3}\.?\d{3}-[\dkK]\b"),
    "correo": re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"),
    # +56 seguido de 8 o 9 dígitos, con o sin espacios o guiones.
    "telefono_56": re.compile(r"\+\s?56[\s-]?\d(?:[\s-]?\d){7,8}\b"),
    # Celular: 9 dígitos que empiezan con 9 (9 1234 5678).
    "celular": re.compile(r"(?<![\d+])\b9[\s-]?\d{4}[\s-]?\d{4}\b"),
    # Fijo con código de área: (2) 2345 6789, 2 2345 6789, (41) 223 4567, 32-2123456.
    "fijo": re.compile(r"(?<![\d+])\(?\b(?:2|[3-7]\d)\)?[\s-]\d{3,4}[\s-]?\d{4}\b"),
}


def variables_de_la_api() -> dict[str, str]:
    """Solo las `PUBLIC_API_DB_*` del `.env`; lo que venga en el entorno manda."""
    valores: dict[str, str] = {}
    if ENV_RAIZ.exists():
        for linea in ENV_RAIZ.read_text(encoding="utf-8").splitlines():
            nombre, separador, valor = linea.partition("=")
            if separador and nombre.strip().startswith("PUBLIC_API_DB_"):
                valores[nombre.strip()] = valor.strip().strip("'\"")
    valores.update({k: v for k, v in os.environ.items() if k.startswith("PUBLIC_API_DB_")})
    return valores


def enmascarar(valor: str) -> str:
    """Deja los 2 primeros y el último carácter; el resto de letras y dígitos va como `*`."""
    if len(valor) <= 3:
        return "*" * len(valor)
    medio = re.sub(r"[\w]", "*", valor[2:-1])
    return f"{valor[:2]}{medio}{valor[-1]}"


def textos(valor: Any) -> Iterator[str]:
    """Los strings de un valor json o jsonb (ya convertido a dict/list), sin las llaves."""
    if isinstance(valor, str):
        yield valor
    elif isinstance(valor, dict):
        for item in valor.values():
            yield from textos(item)
    elif isinstance(valor, list):
        for item in valor:
            yield from textos(item)


def main() -> int:
    variables = variables_de_la_api()
    faltan = {"PUBLIC_API_DB_USER", "PUBLIC_API_DB_PASS", "PUBLIC_API_DB_DATABASE"} - set(variables)
    if faltan:
        print(f"Faltan {sorted(faltan)} en el .env de la raíz o en el entorno", file=sys.stderr)
        return 2

    with psycopg.connect(
        host=variables.get("PUBLIC_API_DB_HOST", HOST_POR_DEFECTO),
        port=int(variables.get("PUBLIC_API_DB_PORT", "5432")),
        user=variables["PUBLIC_API_DB_USER"],
        password=variables["PUBLIC_API_DB_PASS"],
        dbname=variables["PUBLIC_API_DB_DATABASE"],
        options="-c default_transaction_read_only=on",
    ) as conn:
        columnas = [
            nombre
            for (nombre,) in conn.execute(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_schema = 'cpat' AND table_name = 'v_registros' "
                "AND data_type IN ('text', 'character varying', 'json', 'jsonb') ORDER BY ordinal_position"
            ).fetchall()
        ]
        lista = ", ".join(f'"{c}"' for c in columnas)
        filas = conn.execute(f"SELECT id, {lista} FROM cpat.v_registros").fetchall()  # noqa: S608

    conteos: dict[tuple[str, str], int] = defaultdict(int)
    ejemplos: dict[tuple[str, str], list[str]] = defaultdict(list)
    for id_registro, *valores in filas:
        for columna, valor in zip(columnas, valores, strict=True):
            for texto in textos(valor):
                for tipo, patron in PATRONES.items():
                    encontrados = patron.findall(texto)
                    if not encontrados:
                        continue
                    clave = (columna, tipo)
                    conteos[clave] += 1  # valores (no apariciones) con al menos un calce
                    if len(ejemplos[clave]) < EJEMPLOS_POR_COLUMNA:
                        ejemplos[clave].append(f"id {id_registro}: {enmascarar(encontrados[0])}")

    print(f"{len(filas)} registros, {len(columnas)} columnas de texto, json o jsonb revisadas.")
    if not conteos:
        print("Sin calces.")
        return 0
    print(f"\n{'columna':40} {'tipo':12} {'valores':>8}  ejemplos")
    for (columna, tipo), cantidad in sorted(conteos.items(), key=lambda item: -item[1]):
        print(f"{columna:40} {tipo:12} {cantidad:>8}  {'; '.join(ejemplos[(columna, tipo)])}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
