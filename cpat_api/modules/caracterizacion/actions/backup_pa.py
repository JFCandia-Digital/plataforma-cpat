from pypika import Query, Table
import os,json
from cpat_api.modules.caracterizacion.utils.db import DbConnector
import logging
from cpat_api.modules.caracterizacion.utils.helpers import DateTimeEncoder

logger = logging.getLogger(__name__)

schema="cpat"
import datetime
from cpat_api.modules.caracterizacion.actions.s3_actions import put_s3_object, get_s3_url



def backup_to_s3(backup, bucket_name, prefix):
    # Convertir el respaldo a JSON
    backup_json = json.dumps(backup, cls=DateTimeEncoder)
    # Convierte la cadena JSON en bytes, necesario para la función 'put_s3_object'
    backup_json_bytes = backup_json.encode('utf-8')

    # Extraer la fecha de actualización del backup
    from datetime import datetime
    fecha_actualizacion_str =  datetime.utcnow().strftime("%Y-%m-%dT%H_%M_%S")

    # Crear el nombre del archivo, incluyendo la fecha de actualización
    file_name =  f"{fecha_actualizacion_str}/backup_procedimientos.json"

    region_name = os.getenv('AWS_REGION')

    # Guardar el respaldo JSON en S3
    put_s3_object(backup_json_bytes, bucket_name, prefix, file_name, region_name)
    
    # Obtener la URL prefirmada del objeto S3
    url = get_s3_url('get_object', bucket_name, prefix, file_name, region_name)

    return url
                
def create_backup():
    logger.info('Iniciando backup de PA hacia S3')
    try:
        result = create_dump_structs()
        # Agrega las respuestas al objeto del procedimiento administrativo
        backup_url=backup_to_s3(result,os.getenv('S3_UPLOAD_BUCKET_PA'),os.getenv('S3_UPLOAD_PATH_PA','backup'))
        return backup_url

    except Exception:
        logger.exception(f"Error al crear el backup")
        return None

def create_dump_structs():
    pa = Table("procedimiento_administrativo", schema=schema)
    resp = Table("respuestas", schema=schema)
    query_pa = Query.from_(pa).join(resp) \
        .on(pa.id == resp.id_procedimiento) \
        .select(pa.id,
                pa.codigo_procedimiento,
                pa.nombre_proceso_administrativo,
                pa.tipo_procedimiento,
                pa.id_institucion,
                pa.activo,
                pa.estado,
                pa.descripcion,
                pa.fecha_creacion,
                pa.fecha_actualizacion,
                resp.id_pregunta,
                resp.metadata,
                resp.rut_creador,
                resp.fecha_creacion.as_('p_fecha_creacion'),
                resp.fecha_actualizacion.as_('p_fecha_actualizacion'))
    
    logger.debug(query_pa.get_sql())
    with DbConnector(return_cursor=True) as cursor:
        cursor.execute(query_pa.get_sql())
        resultset = cursor.fetchall()
        result = {}
        for item in  resultset:
            result.update(
                {
                    item['id'] : {
                        "nombre_proceso_administrativo" : item['nombre_proceso_administrativo'],
                        "codigo_procedimiento": item['codigo_procedimiento'],
                        "tipo_procedimiento" : item['tipo_procedimiento'],
                        "id_institucion" : item['id_institucion'],
                        "activo" : item['activo'],
                        "estado" : item['estado'],
                        "fecha_creacion" : item['fecha_creacion'],
                        "fecha_actualizacion" : item['fecha_actualizacion'],
                        "respuestas" : []
                    }
                }
            )
        #Preguntas
        for item in resultset:
            result[item['id']]["respuestas"].append(
                {
                    "id_pregunta": item['id_pregunta'],
                    "metadata": item['metadata'],
                    "rut_creador": item["rut_creador"],
                    "p_fecha_creacion": item["p_fecha_creacion"],
                    "p_fecha_actualizacion": item["p_fecha_actualizacion"]
                }
            )

    return result

