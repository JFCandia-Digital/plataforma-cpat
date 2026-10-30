import logging
import os
import pytz
import json
from rq import Queue
from typing import Union
from backend.shared.auditoria_service.auditoria import Auditoria
from flask import request, g
from datetime import datetime
import redis
import re
from functools import wraps


TIME_ZONE   = os.getenv('TIME_ZONE','Chile/Continental')
TIME_FORMAT = os.getenv('TIME_FORMAT',"%Y-%m-%dT%H:%M:%S+03:00")
santiagoTz  = pytz.timezone(TIME_ZONE)

REDIS_HOST = os.getenv('REDIS_HOST', 'cpat-redis')
REDIS_PORT = os.getenv('REDIS_PORT', 6379)
HOST_HEADER_NAME = os.getenv('HOST_HEADER_NAME', 'host')

class CollectorException(Exception):
    pass

def register_record(queue,record):
    auditoria = Auditoria()
    try:
        task = queue.enqueue(
            auditoria.save_audit_register,
            record, 
            job_timeout=os.getenv('JOB_TIME_OUT',1800), 
            result_ttl=os.environ.get('JOB_TTL_TIME', 5000)
        )
        logging.debug(task.id)
    except Exception as e:
        logging.exception(e)
        logging.warning('El registro no se ha procesado.')
        logging.warning(record)


class AuditContext(object):

    def __init__(self, queue_name, redis_host =REDIS_HOST,redis_port=REDIS_PORT):
        self.queue_name = queue_name
        logging.info(f'Conectando a redis {REDIS_HOST}:{REDIS_PORT}')
        conn = redis.Redis(host=REDIS_HOST, port=REDIS_PORT)
        # Cola de tareas (tasks)
        self._queue = Queue(queue_name,connection=conn)

    ACTION_MAP = {
        "POST": "crear",
        "GET": "leer",
        "PATCH": "modificar",
        "DELETE": "borrar",
        "PUT" : "actualizar",
    }

    @staticmethod
    def _get_client_ip(request):
        '''
        Obtiene la IP del cliente desde el header configurado en HOST_HEADER_NAME.
        Acepta tanto el nombre HTTP ('X-Forwarded-For') como el estilo WSGI environ
        ('HTTP_X_FORWARDED_FOR'). Si el header no viene, usa X-Forwarded-For o remote_addr.
        '''
        header_name = HOST_HEADER_NAME
        if header_name.upper().startswith('HTTP_'):
            header_name = header_name[5:].replace('_', '-')

        value = request.headers.get(header_name) or request.headers.get('X-Forwarded-For')
        if value:
            # X-Forwarded-For puede traer varias IPs: "cliente, proxy1, proxy2"
            return value.split(',')[0].strip()
        return request.remote_addr

    def _create_record(self, request, seccion, request_method, data_detalle = None):
        try:
            detalle_dict_record = request.get_json(silent=True) or {}
            id_record = 1
            periodo_id_calculated = None
            if data_detalle:
                periodo_id_calculated = data_detalle.get('current_cpat_period')
                periodo_id_calculated = int(periodo_id_calculated) if periodo_id_calculated else None
                id_record = data_detalle.get('id_record') 
                for key in ('status', 'notification_msg'):
                    if key in data_detalle:
                        detalle_dict_record[key] = data_detalle[key]
            if 'recipients' in detalle_dict_record:
                detalle_dict_record['recipients'] = [r for r in detalle_dict_record['recipients'] if (r.get('correo'))]
        except (UnicodeDecodeError, json.JSONDecodeError) as e:
            detalle_dict_record = {}
            logging.info('No se pudo decodificar el json. Tomando default "{}"')
            logging.exception(e)
        except Exception as e:
            detalle_dict_record = {}
            logging.info('No se pudo decodificar el json. Tomando default "{}"')
            logging.exception(e)

        detalle_record_json_str = json.dumps(detalle_dict_record, ensure_ascii=False)

        record = {
            "usuario_id": request.headers.get('rut'),
            "institucion_id" : request.headers.get('oae'),
            "seccion" : seccion + '/' + self.ACTION_MAP[request_method],
            "accion" : self.ACTION_MAP[request_method],
            "status" : "ok",
            "periodo_id": periodo_id_calculated,
            "registro_afectado": id_record,
            "detalle": detalle_record_json_str,
            "direccion_ip": self._get_client_ip(request),
            "fecha_creacion": datetime.now(santiagoTz).strftime(TIME_FORMAT)
        } 
        return record


    def web_audit(self, seccion, method_to_filter: list = [], check_http_codes_per_path: Union[dict, None] = None, audit_after: bool = False):
        '''
        Funcion que colecta los datos del request que llega al endpoint.

        :param seccion: Identifica la seccion en la cual se implementa.
        :param method_to_filter: Lista de métodos que no se ejecutan. Por defecto es una lista vacía.
        :param check_http_codes_per_path (opcional): 
            Diccionario con el path y los códigos HTTP que deben retornar para ejecutar la auditoría.
            Sirve para ejecutar el path antes de la view function. Así poder acceder a los datos globales
            de Flask
            Por defecto, es None.
            Ejemplo:
                {'path': 'some/path', 'http_codes': ['200']}

        :return: Función decorada con la colección de datos.
        '''

        def decorator(func):
            logging.debug(f'Func decorator: {func}')
            @wraps(func)
            def wrapper(*args,**kwargs):

                # Check if request method is in method_to_filter
                flag_http_method_exclude = False
                record = None
                request_method = request.method
                logging.warning(f'Se recibió método {request_method}')
                if request_method in method_to_filter:
                    flag_http_method_exclude = True

                # Sin Authorization: el token no debe quedar en los logs
                logging.debug(f'Headers: { {k: v for k, v in request.headers.items() if k.lower() != "authorization"} }')
    
                if audit_after:
                    response = func(*args, **kwargs) 
                    data_detalle = getattr(g, 'data', {})
                    record = self._create_record(
                        request,
                        seccion=seccion,
                        request_method=request_method,
                        data_detalle=data_detalle
                    )
                    register_record(self._queue, record)
                    return response

                # Check flag_method
                if not flag_http_method_exclude:
                    if check_http_codes_per_path:
                        logging.info(f'Se recibió el path: {check_http_codes_per_path.get("path")}.')
                        logging.info(f'Se recibieron los códigos HTTP: {check_http_codes_per_path.get("http_codes")}')
                        logging.info(f'Se recibió el request path: {request.path}')
                        # Caso que se ejecutan los códigos HTTP antes de la view function.
                        if re.match(fr"{check_http_codes_per_path.get('path')}", request.path):
                            logging.info(f'Se ejecutarán los códigos HTTP antes de la view function: {request.path}.')
                            # Call the view function and store the response
                            response = func(*args, **kwargs)

                            # Check if the view function was successfully executed
                            if response.status_code in check_http_codes_per_path.get('http_codes'):
                                # Access the data of /some_endpoint through Flask's g object
                                # Get all keys from the g object 'data' key and store them in data_detalle
                                data_detalle = {}
                                data_detalle = g.data
                                logging.info(f'Data detalle: {data_detalle}')  # outputs: {"key1": "value1", "key2": "value2"}

                                # Pass the data to self._create_record()
                                record = self._create_record(
                                    request,
                                    seccion=seccion,
                                    request_method=request_method,
                                    data_detalle=data_detalle
                                )
                                logging.info(f'Registro creado: {record}')

                    else:
                        # Access the data of /some_endpoint through Flask's g object
                        # Get all keys from the g object 'data' key and store them in data_detalle
                        data_detalle = {}
                        data_detalle = g.data
                        logging.info(f'Data detalle: {data_detalle}')  # outputs: {"key1": "value1", "key2": "value2"}
                        record = self._create_record(
                            request,
                            seccion=seccion,
                            request_method=request_method,
                            data_detalle=data_detalle)
                        logging.info(f'Registro creado else: {record}')

                error = False
                try:
                    return func(*args,**kwargs)
                except Exception as e:
                    error = True
                    logging.exception('La ejecución de la operación a encontrado un error')
                    logging.exception(e)
                    raise
                finally:
                    #No se registra nada acá, por que ya se ha registrado en el bloque except
                    if error and record:
                        record['estatus'] = 'error'
                    if not flag_http_method_exclude and record:
                        logging.info('Adding to queue')
                        register_record(self._queue, record)
            
            return wrapper
        return decorator 
