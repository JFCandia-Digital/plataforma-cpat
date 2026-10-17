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
pi = Table('procedimientos_integraciones', schema='cpat')
pa = Table('procedimiento_administrativo', schema='cpat')
alternativas = Table('alternativas', schema='cpat')
tmp_pi = Table('tmp_procedimientos_integraciones', schema='cpat')
excluded = Table('EXCLUDED')

logger = logging.getLogger(__name__)
cache = Cache(os.getenv('REDIS_HOST'), os.getenv('REDIS_PORT'), ttl=180, bd=10)
TIME_FORMAT = os.getenv('TIME_FORMAT', "%Y-%m-%d %H:%M:%S")
TIME_ZONE = os.getenv('TIME_ZONE', 'Chile/Continental')
santiagoTz = pytz.timezone(TIME_ZONE)
TIMEOUT = float(os.getenv("PERIODOS_TIMEOUT") or 5)
NOTIFICADOR_SRV_URL = os.getenv('NOTIFICADOR_SRV_URL')

Lit = CustomFunction('', ['val'])
now = CustomFunction('NOW', [])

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
                    return

                raise ErrorNegocio("Error: ha fallado el proceso de actualización")

            raise ErrorNegocio("Error: Endpoint notificador sin data")

        raise ErrorNegocio("Error: No se pudo establecer conexión con notificador")
    except ErrorNegocio as e:
        #return {"mensaje": str(e)}, 500
        logger.error("%s", str(e))
    except Exception as e:
        #return {"mensaje": "Ha ocurrido una excepción no controlada"}, 500
        logger.exception(f"Error: Ha ocurrido una excepción no controlada: {e}")
    finally:
        fin = datetime.now(santiagoTz)
        logger.info(f"actualiza_procedimientos_integraciones: fin {fin.strftime('%Y-%m-%d %H:%M:%S %Z')} - duración: {fin - inicio}")


def query_integracion_notificador():

    query_insert_tmp = (Query.into(tmp_pi)
                        .columns('id_pa_cpat', 'etapa', 'anio', 'cantidad_trx', 'activo')
                        .insert(Parameter('%s'), Parameter('%s'), Parameter('%s'), Parameter('%s'), Parameter('%s')))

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
                (item['id_pa_cpat'], item['etapa'], item['anno'], item['cantidad_trx'], item['activo'])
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
