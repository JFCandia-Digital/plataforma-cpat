# import
import requests
import logging
import os
import pytz
import json

# from
from pypika import Table, Order, CustomFunction, functions as fn, PostgreSQLQuery as Query
from pypika.terms import Parameter
from backend.modules.caracterizacion.utils.db import DbConnector, Cache
import psycopg2.extras
from datetime import datetime


# Codigo
###   TABLAS   ###
pi = Table("procedimientos_integraciones", schema="cpat")
pa = Table("procedimiento_administrativo", schema="cpat")
alternativas = Table("alternativas", schema="cpat")
tmp_pi = Table("tmp_procedimientos_integraciones", schema="cpat")
excluded = Table("EXCLUDED")

logger = logging.getLogger(__name__)
cache = Cache(os.getenv("REDIS_HOST"), os.getenv("REDIS_PORT"), ttl=180, bd=10)
TIME_FORMAT = os.getenv("TIME_FORMAT", "%Y-%m-%d %H:%M:%S")
TIME_ZONE = os.getenv("TIME_ZONE", "Chile/Continental")
santiagoTz = pytz.timezone(TIME_ZONE)
TIMEOUT = float(os.getenv("PERIODOS_TIMEOUT") or 5)
NOTIFICADOR_SRV_URL = os.getenv("NOTIFICADOR_SRV_URL")

Lit = CustomFunction("", ["val"])
now = CustomFunction("NOW", [])

MAPA_ETAPA_PREGUNTA = {
    128: 37,
    129: 73,
    130: 74,
}
LABEL_CASILLA_UNICA = "Notifica mediante Casilla Única"


class ErrorNegocio(Exception):
    pass


def actualiza_procedimientos_integraciones():
    inicio = datetime.now(santiagoTz)
    logger.info(f"actualiza_procedimientos_integraciones: inicio {inicio.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    try:
        response = requests.get(NOTIFICADOR_SRV_URL, timeout=TIMEOUT)

        if response.ok:
            data = json.loads(response.content)
            if data:
                result = upsert_notificador(data)
                if result:
                    logger.info("Integración realizada con éxito")
                    sincronizar_casilla_unica_integraciones()
                    return

                raise ErrorNegocio("Error: ha fallado el proceso de actualización")

            raise ErrorNegocio("Error: Endpoint notificador sin data")

        raise ErrorNegocio("Error: No se pudo establecer conexión con notificador")
    except ErrorNegocio as e:
        # return {"mensaje": str(e)}, 500
        logger.error("%s", str(e))
    except Exception as e:
        # return {"mensaje": "Ha ocurrido una excepción no controlada"}, 500
        logger.exception(f"Error: Ha ocurrido una excepción no controlada: {e}")
    finally:
        fin = datetime.now(santiagoTz)
        logger.info(
            f"actualiza_procedimientos_integraciones: fin {fin.strftime('%Y-%m-%d %H:%M:%S %Z')} - duración: {fin - inicio}"
        )


def _obtener_ids_casilla_unica(cur) -> dict[int, tuple[int, str]]:
    preguntas = tuple(MAPA_ETAPA_PREGUNTA.values())
    cur.execute(
        """
        SELECT id_alternativa, id_pregunta, labels
        FROM cpat.alternativas
        WHERE id_pregunta IN %s
          AND labels = %s
        """,
        (preguntas, LABEL_CASILLA_UNICA),
    )
    rows = cur.fetchall() or []
    encontrados: dict[int, tuple[int, str]] = {}
    for row in rows:
        if isinstance(row, dict):
            id_alt = row["id_alternativa"]
            id_preg = row["id_pregunta"]
            label = row["labels"]
        else:
            id_alt, id_preg, label = row[0], row[1], row[2]
        encontrados[int(id_preg)] = (int(id_alt), str(label))

    faltantes = [p for p in preguntas if p not in encontrados]
    if faltantes:
        raise ValueError(f"No se encontró la alternativa '{LABEL_CASILLA_UNICA}' para las preguntas: {faltantes}")
    return encontrados


def query_integracion_notificador():

    query_insert_tmp = (
        Query.into(tmp_pi)
        .columns("id_pa_cpat", "etapa", "anio", "cantidad_trx", "activo")
        .insert(Parameter("%s"), Parameter("%s"), Parameter("%s"), Parameter("%s"), Parameter("%s"))
    )

    query_upsert = """
            INSERT INTO cpat.procedimientos_integraciones (id_procedimiento, integracion, id_alternativa,
                        anio, cantidad_trx, activo, fecha_creacion)
            SELECT
                pa.id,
                'notificador' as integracion,
                alt.id_alternativa,
                tmp.anio,
                tmp.cantidad_trx,
                tmp.activo,
                NOW()
            FROM cpat.tmp_procedimientos_integraciones tmp
            JOIN cpat.procedimiento_administrativo pa ON tmp.id_pa_cpat = pa.codigo_procedimiento
            JOIN cpat.alternativas alt ON LOWER(tmp.etapa) = LOWER(alt.labels) AND alt.id_pregunta = 36
            ON CONFLICT (id_procedimiento, integracion, id_alternativa, anio)
            DO UPDATE SET
                cantidad_trx = EXCLUDED.cantidad_trx,
                activo = EXCLUDED.activo,
                fecha_actualizacion = NOW();
        """

    return str(query_insert_tmp), str(query_upsert)


def upsert_notificador(datos_json: dict):
    query_insert, query_upsert = query_integracion_notificador()

    with DbConnector(return_cursor=True) as cur:
        conn = cur.connection
        try:
            conn.autocommit = False
            cur.execute("TRUNCATE TABLE cpat.tmp_procedimientos_integraciones RESTART IDENTITY;")
            valores = [
                (item["id_pa_cpat"], item["etapa"], item["anno"], item["cantidad_trx"], item["activo"])
                for item in datos_json
            ]
            psycopg2.extras.execute_batch(cur, query_insert, valores)
            logger.info(f"Cantidad valores tabla tmp {len(valores)}")

            cur.execute(query_upsert)
            logger.info(f"Upsert finalizado: {cur.rowcount} filas afectadas.")

            conn.commit()
            return True
        except Exception as e:
            logger.error(f"Error en upsert_notificador: {e}")
            conn.rollback()
            return False
        finally:
            conn.autocommit = True


def _obtener_candidatos_casilla_unica(cur) -> list[tuple[int, str]]:
    etapas = tuple(str(etapa) for etapa in MAPA_ETAPA_PREGUNTA.keys())
    cur.execute(
        """
        SELECT DISTINCT pi.id_procedimiento, pi.id_alternativa
        FROM cpat.procedimientos_integraciones pi
        INNER JOIN cpat.procedimiento_administrativo pa
            ON pa.id = pi.id_procedimiento
        WHERE pi.id_alternativa::text IN %s
          AND pi.cantidad_trx > 0
          AND pa.estado <> 'Eliminado'
        """,
        (etapas,),
    )
    rows = cur.fetchall() or []
    candidatos: list[tuple[int, str]] = []
    for row in rows:
        if isinstance(row, dict):
            id_proc = row["id_procedimiento"]
            etapa = row.get("etapa", row.get("id_alternativa"))
        else:
            id_proc, etapa = row[0], row[1]
        candidatos.append((int(id_proc), str(etapa).strip()))
    return candidatos


def _upsert_respuesta_casilla_unica(
    cur,
    id_procedimiento: int,
    id_pregunta: int,
    id_alt: int,
    label: str,
    now_str: str,
) -> str | None:
    metadata_json = json.dumps(
        {
            "id_alternativas_escogidas": [id_alt],
            "texto_libre": label,
        }
    )

    cur.execute(
        """
        INSERT INTO cpat.respuestas (
            id_procedimiento,
            id_pregunta,
            id_alternativa,
            metadata,
            texto_libre,
            rut_creador,
            fecha_creacion,
            fecha_actualizacion,
            indice,
            index_alternativa
        )
        VALUES (%s, %s, %s, %s, %s, NULL, %s, %s, 1, 1)
        ON CONFLICT (id_pregunta, id_procedimiento, indice, index_alternativa)
        DO UPDATE SET
            id_alternativa = EXCLUDED.id_alternativa,
            metadata = EXCLUDED.metadata,
            texto_libre = EXCLUDED.texto_libre,
            fecha_actualizacion = EXCLUDED.fecha_actualizacion
        WHERE cpat.respuestas.id_alternativa IS DISTINCT FROM EXCLUDED.id_alternativa
        RETURNING (xmax = 0) AS es_insercion
        """,
        (
            id_procedimiento,
            id_pregunta,
            id_alt,
            metadata_json,
            label,
            now_str,
            now_str,
        ),
    )
    row = cur.fetchone()
    if not row:
        return None
    if isinstance(row, dict):
        es_insercion = row.get("es_insercion")
        if es_insercion is None:
            es_insercion = next(iter(row.values()))
    else:
        es_insercion = row[0]
    return "insertada" if bool(es_insercion) else "actualizada"


def sincronizar_casilla_unica_integraciones():
    now_str = datetime.now(santiagoTz).strftime(TIME_FORMAT)
    insertadas = 0
    actualizadas = 0
    with DbConnector(return_cursor=True) as cur:
        conn = cur.connection
        try:
            conn.autocommit = False
            ids_por_pregunta = _obtener_ids_casilla_unica(cur)
            candidatos = _obtener_candidatos_casilla_unica(cur)
            for id_procedimiento, etapa in candidatos:
                id_pregunta = MAPA_ETAPA_PREGUNTA[int(str(etapa).strip())]
                id_alt, label = ids_por_pregunta[id_pregunta]
                resultado = _upsert_respuesta_casilla_unica(
                    cur=cur,
                    id_procedimiento=id_procedimiento,
                    id_pregunta=id_pregunta,
                    id_alt=id_alt,
                    label=label,
                    now_str=now_str,
                )
                if resultado == "insertada":
                    insertadas += 1
                elif resultado == "actualizada":
                    actualizadas += 1
            conn.commit()
            logger.info(
                f"sincronizar_casilla_unica_integraciones: {insertadas} insertadas, {actualizadas} sobrescritas."
            )
        except Exception as e:
            conn.rollback()
            logger.exception(f"Error en sincronizar_casilla_unica_integraciones: {e}")
        finally:
            conn.autocommit = True
