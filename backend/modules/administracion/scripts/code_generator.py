## enviar el codigo a PISEE con la clase GestorCodigos y luego hacer un update de la tabla cpat.procedimiento_administrativo
import json
import logging
from selectors import SelectSelector

import psycopg2
from psycopg2.extras import execute_values
from pypika import Schema, functions as fn, PostgreSQLQuery as Query
from pypika import Order, Query, Table, Field

from backend.shared.db_connector.connector import DbConnector
from backend.modules.administracion.scripts.gestor_codigo import GestorCodigos
from backend.modules.administracion.scripts.exception import ExceptionProcedure
from backend.modules.administracion.utils.correo_template import agregar_firma_correos
from backend.modules.administracion.notificaciones.notificacion import find_auto_notifications
from backend.modules.administracion.notificaciones.models import Notification
from backend.modules.administracion.notificaciones.encryptors import Base64NotificationEncryptor
from backend.modules.administracion.notificaciones.services import DGDEmailNotificationService
from backend.modules.administracion.endpoints import emails_endpoints
from backend.modules.administracion.models import db_manager_emails
import os
from datetime import datetime, time, timedelta
import pytz
import threading
from rq import get_current_job

logger = logging.getLogger(__name__)

"""
TABLAS
"""
cpat = Schema("cpat")
procedimiento_administrativo = cpat.procedimiento_administrativo
instituciones = cpat.instituciones
periods = cpat.periodos
periods_oaes = cpat.periodos_instituciones
tareas_programadas = cpat.tareas_programadas
auditoria = cpat.auditoria_integracion_cod


def get_oae_list():
    """
    Obtiene una lista actualizada de los id
    de las instituciones (OAE) que ese encuentran vigentes
    """

    query_oae_list = (
        Query.from_(instituciones)
        .select(instituciones.id)
        .as_("id_institucion")
        .join(procedimiento_administrativo)
        .on(instituciones.id == procedimiento_administrativo.id_institucion)
        .where(instituciones.vigente == True)
        .where(procedimiento_administrativo.estado.notin(["Eliminado"]))
        .where(procedimiento_administrativo.codigo_procedimiento.isnull())
        .where(procedimiento_administrativo.activo == True)
        .groupby(instituciones.id)
    ).get_sql()

    with DbConnector() as cursor:
        cursor.execute(query_oae_list)
        oae_list = cursor.fetchall()

    id_values = []
    for id in oae_list:
        id_values.append(id["id"])
    logger.info(f"Lista de instituciones {id_values}, {type(id_values)}")
    return id_values


def get_last_pa_code_and_null(oae_id):
    """
    Obtiene el ultimo codigo de PA de cada OAE y los registros que
    no tienen codigo de PA
    """
    # Change-log:
    # 19-ene-2024: Se cambia a nombre_proceso_administrativo en lugar
    # de la descripcion de la institucion

    last_pa_code_query = f"SELECT * from cpat.f_max_correlativo_pa(%s)"
    """
    last_pa_code_query = (
        Query.from_(procedimiento_administrativo)
        .select(
            procedimiento_administrativo.codigo_procedimiento.as_('max_codigo_procedimiento'),
            procedimiento_administrativo.id_institucion,
            instituciones.codigo.as_('codigo')
        )
        .join(instituciones)
        .on(procedimiento_administrativo.id_institucion == instituciones.id)
        .where(
            (procedimiento_administrativo.codigo_procedimiento.isnotnull()) &
            (procedimiento_administrativo.id_institucion == oae_id)
        )
        .orderby(
            procedimiento_administrativo.id, order=Order.desc
        )
        .limit(1)
        .get_sql()
    )
    """

    logger.info(f"Ejecutando query {last_pa_code_query}")

    null_pa_codes_query = (
        Query.from_(procedimiento_administrativo)
        .select(
            procedimiento_administrativo.tipo_procedimiento,
            instituciones.codigo,
            procedimiento_administrativo.id,
            procedimiento_administrativo.nombre_proceso_administrativo.as_("descripcion"),
        )
        .where(procedimiento_administrativo.codigo_procedimiento.isnull())
        .where(procedimiento_administrativo.activo == True)
        .where(procedimiento_administrativo.id_institucion == oae_id)
        .where(procedimiento_administrativo.estado.isin(["Pendiente", "Completado"]))
        .join(instituciones)
        .on(procedimiento_administrativo.id_institucion == instituciones.id)
        .orderby(procedimiento_administrativo.id)
    ).get_sql()

    logger.info(f"Ejecutando query {null_pa_codes_query}")

    with DbConnector() as cursor:
        """
        cursor.execute(last_pa_code_query)
        last_pa_code = cursor.fetchall()
        """
        cursor.execute(last_pa_code_query, (oae_id,))
        last_pa_code = cursor.fetchall()
        cursor.execute(null_pa_codes_query)
        null_pa_codes = cursor.fetchall()

    logger.info(f"Ultimos codigos {last_pa_code}")
    logger.info(f"PA sin codigos {null_pa_codes}")
    if last_pa_code[0]["f_max_correlativo_pa"] is None:
        logger.info(f"Ocurrio un error en la función que obtiene ultimo correlativo y esta retorno null")
        return [], []
    return last_pa_code, null_pa_codes


def insert_pa_codes_into_db(update_processes: list):
    """
    Inserta los códigos de Procedimiento Administrativo en la columna codigo_procedimiento de la tabla procedimiento_administrativo.
    """
    with DbConnector() as cursor:
        for process in update_processes:
            # Actualiza el registro correspondiente con el valor concatenado
            update_query = (
                Query.update(procedimiento_administrativo)
                .set(procedimiento_administrativo.id_codificador, process["id_codificador"])
                .set(procedimiento_administrativo.padre_codificador, process["padre_codificador"])
                .where(
                    procedimiento_administrativo.id == process["id"]
                )  # Suponiendo que el índice corresponde al ID del registro en la base de datos
            )
            logger.info(f"Generando query para insertar Codigo {update_query}")
            cursor.execute(update_query.get_sql())


def close_period(period_id):
    with DbConnector() as cursor:
        cursor.execute(Query.update(periods).set(periods.habilitado, False).where(periods.id == period_id).get_sql())
        cursor.execute(
            Query.update(periods_oaes)
            .set(periods_oaes.habilitado, False)
            .where(periods_oaes.periodo_id == period_id)
            .get_sql()
        )


def populate_bechas_instituciones(period_id):
    with DbConnector() as cursor:
        query = "select * from cpat.f_calculo_brechas(%s);"
        cursor.execute(query, (period_id,))
        data = cursor.fetchall()
        result = data[0]["f_calculo_brechas"]
        logger.info(f"Resultado de f_calculo_brechas: {result}")


def check_period_and_date(period_id, date):
    with DbConnector() as cursor:
        cursor.execute(
            Query.from_(periods).select("*").where(periods.id == period_id).where(periods.fecha_fin == date).get_sql()
        )
        if cursor.fetchone():
            return True


def oae_code_generator(oae_cod):
    """
    Generates a modified OAE code by removing the first part and all dashes.

    Args:
        oae_cod (str): The original OAE code.

    Returns:
        str: The modified OAE code.

    Example:
        >>> oae_code_generator('OAE-ABC-123')
        'ABC123'
    """
    return "-".join(oae_cod.split("-")[1:]).replace("-", "")


def create_code_generator_data(procedimiento: dict, cod_number: str) -> dict:
    """
    Crea el diccionario que se envia al servicio Gestor de Codigos
    """
    prepare_data = {
        "tipo_registro": str(procedimiento["tipo_procedimiento"]),
        "codigo_oae": str(procedimiento["codigo"]),
        "numero_oae": str(oae_code_generator(procedimiento["codigo"])),
        "correlativo": str(cod_number),
    }
    data = {"descripcion": procedimiento.get("descripcion"), "info_extra": json.dumps(prepare_data)}
    return data


def iterate_insertion_codes(period_id, date, url=None, key=None):
    """
    Esta funcion invoca la creacion de codigos
    por cada institucion
    """
    logger.info("iterate_insertion_codes")
    if not url and os.getenv("URL_GESTOR_CODIGO"):
        url = os.getenv("URL_GESTOR_CODIGO") + "/admin/codificacion/31/codigo"
    if not key:
        key = os.getenv("KEY_GESTOR_CODIGO")
    integration_pa_with_decodificador(period_id, date, url, key)
    close_period(period_id)


def set_pa_code_per_oae(oae_id, period_id, date, url, key):
    """
    Crea e inserta el codigo de PA para cada OAE en la columna codigo_procedimiento de la
    tabla procedimiento_administrativo
    Sigue la regla: https://arkho.atlassian.net/browse/CP-430
    """

    last_pa_code, null_pa_codes = get_last_pa_code_and_null(oae_id)

    update_processes = []
    if check_period_and_date(period_id, date):
        try:
            endpoint = GestorCodigos(endpoint=url, priv_key=key)
        except TypeError:
            logger.info("Hubo un error en la conexion al gestor de Codigo")
            return []

        max_correlativo = last_pa_code[0]["f_max_correlativo_pa"]
        for procedimiento in null_pa_codes:
            """
                cod_number = '{:05}'.format(int(last_pa_oae_code.get(
                    oae_code_generator(procedimiento['codigo']), '00000').split('-')[-1]) + 1
                )
            """
            max_correlativo += 1
            cod_number = "{:05}".format(max_correlativo)
            new_code = (
                f"{procedimiento['tipo_procedimiento']}-{oae_code_generator(procedimiento['codigo'])}-{cod_number}"
            )
            logger.debug("Imprimiendo new_code".center(30, "-"))
            logger.debug(new_code)
            # last_pa_oae_code[oae_code_generator(procedimiento['codigo'])] = new_code

            mandatory_fields = ["id", "codigo", "descripcion", "tipo_procedimiento"]
            if not all(field in procedimiento for field in mandatory_fields):
                logger.info(
                    f"El procedimiento con id {procedimiento['id']} no tiene todos los campos necesarios para generar el codigo"
                )
                raise ExceptionProcedure(
                    f"El procedimiento {procedimiento} no tiene todos los campos necesarios para generar el codigo"
                )

            logger.info("Procedimiento administrativo asociado".center(90, "-"))
            logger.info(f"PA: {procedimiento} Codigo: {cod_number}")
            data = create_code_generator_data(procedimiento, cod_number)
            response = endpoint.pull_nuevo_codigo(json.dumps(data))
            logger.info(f"\nResponse del servicio Gestor de Codigos: {response}")
            update_processes.append({"id": procedimiento["id"], "codigo_procedimiento": new_code})

        insert_pa_codes_into_db(update_processes)
        return update_processes

    logger.info(f"La fecha de fin se modificó, porque no existe el periodo con id {period_id} y fecha de fin {date}.")
    return []


def enviar_notificacion_programada(notificacion_id, destinatarios, mes):

    try:
        logger.info(f"Esta es la tarea programada de prueba que se ejecuta")
        data_notification = {
            "notificationId": notificacion_id,
            "bodyParameters": {},
            "subjectParameters": {"mes": mes},
            "recipients": destinatarios,
        }

        desired_auto_notification = find_auto_notifications(id=notificacion_id)[0]
        from backend.shared.entorno import es_produccion

        if not es_produccion():
            desired_auto_notification["subject"] += " - DEVEL"

        html_body = agregar_firma_correos(desired_auto_notification["body"])
        notification = Notification(
            subject=str(desired_auto_notification["subject"]).format(**data_notification["subjectParameters"]),
            body=str(html_body).format(**data_notification["bodyParameters"]),
        )
        para = [os.getenv("DEFAULT_NOTIFICATION_EMAIL", "tramites@digital.gob.cl")]

        corte_cantidad_emails = 40
        lista = list(set(destinatarios))  # por regla de negocio, los recipientes deben estar ocultos
        cantidad_emails = len(lista)
        lista_auxiliar = []
        if cantidad_emails > corte_cantidad_emails:
            lista_auxiliar = [
                lista[i : i + corte_cantidad_emails] for i in range(0, cantidad_emails, corte_cantidad_emails)
            ]

        if len(lista_auxiliar) > 1:
            for item in lista_auxiliar:
                notification_service = DGDEmailNotificationService(notification_encryptor=Base64NotificationEncryptor())
                notification_service.send_notification(to=para, recipients=item, notification=notification)
        else:
            notification_service = DGDEmailNotificationService(notification_encryptor=Base64NotificationEncryptor())
            notification_service.send_notification(to=para, recipients=destinatarios, notification=notification)

        return True
    except Exception as e:
        logger.error(f"Error en la tarea programada {e}")
        return False


def llamada_servicio_notificaciones(notificacion_id, mes, nivel_notificacion):
    try:
        endpoints_emails = emails_endpoints.EmailsEndpoints(db_manager_emails.DBEmailsManager)
        data_emails, status = endpoints_emails.get(nivel_notificacion=nivel_notificacion)
        if status == 200 and data_emails != []:
            correos = [mail["correo"] for mail in data_emails]
            correos = correos
            respuesta_notificacion = enviar_notificacion_programada(
                notificacion_id=notificacion_id, destinatarios=correos, mes=mes
            )
            if respuesta_notificacion:
                logger.info("Envio de notificaciones exitoso")
            else:
                logger.error("Error en el envio de notificaciones - id notificacion no encontrado o no se envio")
        else:
            logger.error("No se han encontrado emails")
    except Exception as e:
        logger.error(f"ha ocurrido un error {e}")


def integration_pa_with_decodificador(period_id, date, url, key):
    """
    Integración con decodificador - inserta, actualiza o elimina en decodificador
    """
    if check_period_and_date(period_id, date):
        sincronizar_registros_decodificador(url, key)


def sincronizar_registros_decodificador(url=None, key=None):
    """
    Inserta, actualiza o elimina en decodificador los registros con estado_modificacion_registro=true
    """
    # Si no vienen url o key se toman de las variables de entorno, igual que create_cron_job
    if not url and os.getenv("URL_GESTOR_CODIGO"):
        url = os.getenv("URL_GESTOR_CODIGO") + "/admin/codificacion/31/codigo"
    if not key:
        key = os.getenv("KEY_GESTOR_CODIGO")

    error_endpoint = False
    try:
        endpoint = GestorCodigos(endpoint=url, priv_key=key)
    except TypeError:
        error_endpoint = True

    if not error_endpoint:
        query = (
            "SELECT id_oae, codigo_oae, numero_oae, id_registro, codigo_registro, id_codificador, "
            "padre_codificador, codigo_rnt, nombre, tipo_registro, tipo_registro_descripcion, "
            "estado_registro, area_responsable, cargo_responsable, numero_ley, url_ley, "
            "otras_fuentes_normativas, otras_fuentes, pago_asociado, otros_pagos, tipo_usuario, url_inicio, "
            "url_ficha_chileatiende, notificaciones_practicadas, etapas_notificaciones, fecha_creacion, "
            "fecha_actualizacion, fecha_fin_vigencia, estado_modificacion_registro "
            "from cpat.v_registros_codificador where estado_modificacion_registro=true "
            "order by estado_registro desc, codigo_registro desc"
        )

        TIME_ZONE = os.getenv("TIME_ZONE", "Chile/Continental")
        TIME_FORMAT = os.getenv("TIME_FORMAT", "%Y-%m-%dT%H:%M:%S+03:00")
        santiagoTz = pytz.timezone(TIME_ZONE)
        fecha_actualizacion = datetime.now(santiagoTz).strftime(TIME_FORMAT)

        with DbConnector() as cursor:
            estado_original_autocommit = cursor.connection.autocommit
            cursor.connection.autocommit = False
            buffer_auditoria = []
            buffer_insercion_exito = []
            buffer_actualizados_exito = []
            contador = 0

            job = get_current_job()
            cursor.execute(
                "SELECT count(*) as total from cpat.v_registros_codificador where estado_modificacion_registro=true"
            )
            total_registros = cursor.fetchone()["total"]
            registros_leidos = 0

            cursor.execute(query)
            for item_pa in cursor:
                registros_leidos += 1
                if job is not None and total_registros > 0:
                    job.meta["avance"] = 100 * registros_leidos / total_registros
                    job.save_meta()
                try:
                    procesado = False
                    exito = False
                    mensaje = None
                    status = None
                    id_procesado = item_pa["id_registro"]
                    estado_registro = item_pa["estado_registro"]
                    estado_modificacion_registro = item_pa["estado_modificacion_registro"]
                    codigo_registro = item_pa["codigo_registro"]
                    id_codificador = item_pa["id_codificador"]

                    if (
                        estado_registro.lower() == "vigente"
                        and estado_modificacion_registro is True
                        and not codigo_registro is None
                        and id_codificador is None
                    ):
                        logger.info(f"Codificador: creando registro {codigo_registro} (id_registro {id_procesado})")
                        data = create_body_data_endpoint(item_pa, (codigo_registro.split("-"))[2], "crear")
                        endpoint.set_url("/agregar")
                        response, status_flag = endpoint.pull_nuevo_codigo(json.dumps(data))

                        recuperado = None
                        if not (status_flag and response["status"] == 200) and response["status"] in (200, 409):
                            # 200 sin body legible o 409 "ya existe": el código pudo quedar creado en el
                            # codificador sin que recibiéramos su id, se recupera consultándolo
                            recuperado = recuperar_codigo_decodificador(endpoint, codigo_registro, id_procesado)

                        if status_flag and response["status"] == 200:
                            id_codificador = response["id"]
                            padre_codificador = response["padre"]
                            mensaje = json.dumps({"id_codificador": id_codificador, "padre": padre_codificador})
                            status = 200
                            exito = True
                            buffer_insercion_exito.append((id_procesado, id_codificador, padre_codificador))
                            logger.info(
                                f"Codificador: registro {codigo_registro} creado con id_codificador {id_codificador}"
                            )
                        elif recuperado:
                            id_codificador, padre_codificador = recuperado
                            mensaje = json.dumps(
                                {
                                    "id_codificador": id_codificador,
                                    "padre": padre_codificador,
                                    "detalle": f"Recuperado desde codificador ({response['status']})",
                                }
                            )
                            status = 200
                            exito = True
                            buffer_insercion_exito.append((id_procesado, id_codificador, padre_codificador))
                            logger.info(
                                f"Codificador: registro {codigo_registro} recuperado con id_codificador {id_codificador}"
                            )
                        else:
                            mensaje = f"Inserción Fallida - {response['mensaje']}"
                            status = response["status"]
                            logger.error(f"Codificador: error al crear {codigo_registro} - {status} {mensaje}")

                        procesado = True
                        contador += 1

                    elif (
                        estado_registro.lower() == "vigente"
                        and estado_modificacion_registro is True
                        and not codigo_registro is None
                        and not id_codificador is None
                    ):
                        logger.info(
                            f"Codificador: actualizando registro {codigo_registro} (id_codificador {id_codificador})"
                        )
                        data = create_body_data_endpoint(item_pa, codigo_registro, "modificar")
                        endpoint.set_url(f"/{codigo_registro}/modificar")
                        response, status_flag = endpoint.pull_nuevo_codigo(json.dumps(data))

                        if response["status"] == 200:
                            # 200 sin body legible también se da por actualizado: el id ya está guardado
                            status, mensaje = (200, "Actualizado Correctamente")
                            exito = True
                            logger.info(f"Codificador: registro {codigo_registro} actualizado")
                        else:
                            status, mensaje = (response["status"], f"Actualización Fallida - {response['mensaje']}")
                            logger.error(f"Codificador: error al actualizar {codigo_registro} - {status} {mensaje}")

                        procesado = True
                        contador += 1

                    elif (
                        estado_registro.lower() == "no vigente"
                        and estado_modificacion_registro is True
                        and not codigo_registro is None
                        and not id_codificador is None
                    ):
                        logger.info(
                            f"Codificador: eliminando vigencia del registro {codigo_registro} (id_codificador {id_codificador})"
                        )
                        endpoint.set_url(f"/{codigo_registro}/eliminarVigencia")
                        data = create_body_data_endpoint(item_pa, codigo_registro, "eliminar")
                        response, status_flag = endpoint.pull_nuevo_codigo(json.dumps(data))

                        if response["status"] == 200:
                            status, mensaje = (200, "Eliminado Correctamente")
                            exito = True
                            logger.info(f"Codificador: vigencia del registro {codigo_registro} eliminada")
                        else:
                            status, mensaje = (response["status"], f"Eliminación Fallida - {response['mensaje']}")
                            logger.error(f"Codificador: error al eliminar {codigo_registro} - {status} {mensaje}")
                        procesado = True
                        contador += 1

                except Exception as e:
                    procesado = True
                    mensaje = json.dumps(str(e)[0:1000])
                    status = 500
                    contador += 1
                finally:
                    if procesado:
                        buffer_auditoria.append((id_procesado, mensaje, status, fecha_actualizacion))
                        if exito:
                            buffer_actualizados_exito.append(id_procesado)

                if contador >= 1000:
                    try:
                        persist_api_result(cursor, buffer_insercion_exito, buffer_auditoria, buffer_actualizados_exito)
                        cursor.connection.commit()
                    except Exception as e:
                        logger.error(f"error - {e}")
                        cursor.connection.rollback()
                    finally:
                        buffer_actualizados_exito.clear()
                        buffer_insercion_exito.clear()
                        buffer_auditoria.clear()
                        contador = 0

            try:
                persist_api_result(cursor, buffer_insercion_exito, buffer_auditoria, buffer_actualizados_exito)
                cursor.connection.commit()
            except Exception as e:
                cursor.connection.rollback()
                logger.error(f"error - {e}")
            finally:
                cursor.connection.autocommit = estado_original_autocommit


def recuperar_codigo_decodificador(endpoint, codigo_registro, id_registro):
    """
    Busca en el codificador un código ya creado y valida que pertenezca al mismo registro
    Retorna (id_codificador, padre_codificador) o None si no existe o es de otro registro
    """
    codigo = endpoint.consultar_codigo(codigo_registro)
    if codigo is None:
        return None
    try:
        id_registro_codificador = json.loads(codigo.get("info_extra") or "{}").get("id_registro")
    except (TypeError, ValueError):
        id_registro_codificador = None
    if str(id_registro_codificador) != str(id_registro):
        logger.error(
            f"Codificador: choque de código {codigo_registro}, en codificador pertenece a "
            f"id_registro {id_registro_codificador} y localmente a {id_registro}"
        )
        return None
    return codigo["id"], codigo["padre"]


def actualizar_codigos_decodificador():
    """
    Ejecución manual de la sincronización con decodificador (url y key se toman del entorno)
    """
    logger.info("actualizar_codigos_decodificador: inicio")
    sincronizar_registros_decodificador(None, None)
    logger.info("actualizar_codigos_decodificador: fin")


def get_view_registros_codificador():
    """
    Obtiene todos los registros del codificador
    """

    query = "SELECT * from cpat.v_registros_codificador order by estado_registro desc, codigo_registro desc"

    with DbConnector() as cursor:
        cursor.execute(query)
        pa_data = cursor.fetchall()

    if pa_data is None:
        logger.info(f"Ocurrió un error en la función que obtiene ultimo correlativo y esta retorno null")
        return [], []
    return pa_data


def get_max_correlativo_per_oae(oae_id):
    """
    Obtiene el ultimo codigo de PA de cada OAE
    """

    last_pa_code_query = "SELECT * from cpat.f_max_correlativo_pa(%s)"

    with DbConnector() as cursor:
        cursor.execute(last_pa_code_query, (oae_id,))
        last_pa_code = cursor.fetchall()

    if last_pa_code[0]["f_max_correlativo_pa"] is None:
        logger.info(f"Ocurrió un error en la función que obtiene ultimo correlativo y esta retorno null")
        return [], []
    return last_pa_code[0]["f_max_correlativo_pa"]


def create_body_data_endpoint(procedimiento: dict, cod_number: str, change_head: str) -> dict:
    """
    Crea el diccionario que se envia al servicio Gestor de Codigos
    """
    prepare_data = {
        "codigo_oae": procedimiento["codigo_oae"],
        "numero_oae": procedimiento["numero_oae"],
        "correlativo": cod_number,
        "id_institucion": procedimiento["id_oae"],
        "id_registro": procedimiento["id_registro"],
        "codigo_rnt": procedimiento["codigo_rnt"],
        # "nombre": procedimiento['nombre'],
        # "descripcion": procedimiento['descripcion'],
        "tipo_registro": procedimiento["tipo_registro"],
        "tipo_registro_descripcion": procedimiento["tipo_registro_descripcion"],
        "estado_registro": procedimiento["estado_registro"],
        "area_responsable": procedimiento["area_responsable"],
        "cargo_responsable": procedimiento["cargo_responsable"],
        "numero_ley": procedimiento["numero_ley"],
        "url_ley": procedimiento["url_ley"],
        "otras_fuentes_normativas": procedimiento["otras_fuentes_normativas"],
        "otras_fuentes": procedimiento["otras_fuentes"],
        "pago_asociado": procedimiento["pago_asociado"],
        "otros_pagos": procedimiento["otros_pagos"],
        "url_inicio": procedimiento["url_inicio"],
        "url_ficha_chileatiende": procedimiento["url_ficha_chileatiende"],
        "notificaciones_practicadas": procedimiento["notificaciones_practicadas"],
        "etapas_notificaciones": procedimiento["etapas_notificaciones"],
        "fecha_creacion": str(procedimiento["fecha_creacion"]) if not procedimiento["fecha_creacion"] is None else None,
        "fecha_actualizacion": str(procedimiento["fecha_actualizacion"])
        if not procedimiento["fecha_actualizacion"] is None
        else None,
        "fecha_fin_vigencia": str(procedimiento["fecha_fin_vigencia"])
        if not procedimiento["fecha_fin_vigencia"] is None
        else None,
    }
    data = {"descripcion": procedimiento.get("nombre"), "info_extra": json.dumps(prepare_data)}

    if change_head == "modificar":
        data["padre"] = procedimiento.get("padre_codificador")
        data["id"] = procedimiento.get("id_codificador")
    elif change_head == "eliminar":
        data["obs"] = "Eliminación por parte de la oae"
        data["id"] = procedimiento.get("id_codificador")

    return data


def update_estado_modificacion_registro_pa():
    """
    Actualiza estado modificacion registros pa
    """
    with DbConnector() as cursor:
        update_query = Query.update(procedimiento_administrativo).set(
            procedimiento_administrativo.estado_modificacion_registro, False
        )
        logger.info(f"Modificando estado de registros {update_query}")
        cursor.execute(update_query.get_sql())


def gestion_tarea_programada_historico():
    from backend.modules.administracion.utils.create_cron_job import agregar_tarea_programada_historico

    with DbConnector() as cursor:
        query = "Select count(1) from cpat.tareas_programadas"
        cursor.execute(query)
        data = cursor.fetchall()
        if data[0]["count"] == 0:
            agregar_tarea_programada_historico()
            # tarea_programada_historico()


def obtener_fecha_primer_dia_mes_siguiente():

    # today = datetime.now().date()
    fecha = datetime.now(pytz.timezone("Chile/Continental"))
    # fecha = obtener_fecha_primer_dia_mes_siguiente(fecha_actual)

    if fecha.month == 12:
        fecha_siguiente_mes = fecha.replace(year=fecha.year + 1, month=1, day=1)
    else:
        fecha_siguiente_mes = fecha.replace(month=fecha.month + 1, day=1)

    # hora_proceso = time(hour=2, minute=20)
    # hora_proceso = time(minute=15)
    hora_proceso = time(hour=5)
    return datetime.combine(fecha_siguiente_mes, hora_proceso)


def obtener_fecha_dia_siguiente():

    # today = datetime.now().date()
    fecha = datetime.now(pytz.timezone("Chile/Continental"))
    delta_dia = timedelta(days=1)
    fecha_dia_siguiente = fecha + delta_dia
    hora_proceso = time(hour=5)
    return datetime.combine(fecha_dia_siguiente, hora_proceso)


def hilo_historico_cpat():
    logger.info(f"Ejecución historico")
    try:
        with DbConnector() as cursor:
            query = "select historico.f_guardado_historico();"
            cursor.execute(query)
    except Exception:
        logger.exception("Error en ejecución función historico")
        raise


def tarea_programada_historico():
    from backend.modules.administracion.utils.create_cron_job import agregar_tarea_programada_historico

    fecha_actualizacion = datetime.now(pytz.timezone("Chile/Continental"))
    fecha_verificacion = fecha_actualizacion.date().isoformat()
    flag_ejecucion = True

    try:
        with DbConnector() as cursor:
            logger.info(f"****************************")
            logger.info(f"Búsqueda de tarea para el día de hoy")

            query_tarea = "Select id from cpat.tareas_programadas where estado='Pendiente' and fecha_limite::DATE = %s"
            cursor.execute(query_tarea, (str(fecha_verificacion),))
            id_tarea = cursor.fetchone()

            if id_tarea:
                # El histórico va antes de marcar la tarea: la conexión es autocommit y si falla debe quedar Pendiente
                logger.info(f"****************************")
                logger.info(f"Ejecución procedimiento historico")
                hilo_historico_cpat()

                logger.info(f"****************************")
                logger.info(f"Actualización tarea anterior")
                update_query = (
                    Query.update(tareas_programadas)
                    .set(tareas_programadas.estado, "Completada")
                    .set(tareas_programadas.fecha_actualizacion, fecha_actualizacion)
                    .where(tareas_programadas.id == id_tarea["id"])
                )
                cursor.execute(update_query.get_sql())

                logger.info(f"****************************")
                logger.info(f"Creación en base de nueva tarea programada")
                fecha_tarea = obtener_fecha_primer_dia_mes_siguiente()

                query_tarea = (
                    Query.into(tareas_programadas)
                    .columns(
                        tareas_programadas.nombre_tarea,
                        tareas_programadas.descripcion,
                        tareas_programadas.fecha_creacion,
                        tareas_programadas.fecha_limite,
                        tareas_programadas.estado,
                    )
                    .insert(
                        (
                            "tarea_programada_historico",
                            "Creación de tarea programada para generar reporte mensual de historico cpat",
                            fecha_actualizacion,
                            fecha_tarea,
                            "Pendiente",
                        )
                    )
                )
                cursor.execute(str(query_tarea))
            else:
                logger.info(f"****************************")
                logger.info(f"No existe tarea para el día de hoy")

    except Exception as e:
        logger.error(f"Error: {e}")
        flag_ejecucion = False
    finally:
        agregar_tarea_programada_historico()
        return flag_ejecucion


def persist_api_result(cursor, pa_insert, audit_insert, pa_update):
    # Cursor nuevo de la misma conexión: execute_values necesita un cursor psycopg2 y el cursor
    # del llamador se está recorriendo, ejecutar sobre él descarta el resultado del SELECT
    with cursor.connection.cursor() as raw_cursor:
        if pa_insert:
            query_pa_insert = (
                "UPDATE cpat.procedimiento_administrativo AS t SET id_codificador = v.id_codificador,"
                "padre_codificador = v.padre_codificador FROM (VALUES %s) As v(id, id_codificador, "
                "padre_codificador) WHERE t.id = v.id"
            )
            execute_values(raw_cursor, query_pa_insert, pa_insert)

        if pa_update:
            query_pa_update = (
                "UPDATE cpat.procedimiento_administrativo SET estado_modificacion_registro = FALSE WHERE id = ANY(%s)"
            )
            raw_cursor.execute(query_pa_update, (pa_update,))

        if audit_insert:
            query_auditoria = (
                "INSERT INTO cpat.auditoria_integracion_cod (pa_id, detalle, codigo_estado, fecha_creacion) values %s"
            )
            execute_values(raw_cursor, query_auditoria, audit_insert)
