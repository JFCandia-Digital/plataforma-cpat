from datetime import datetime, timedelta
import logging
import psycopg2.errors
from pypika import Order, functions as fn
import pytz

from cpat_api.modules.administracion.models.base_db_manager import BaseDBMaganer
from cpat_api.modules.administracion.models.extra_periods import Transactions
from cpat_api.modules.administracion.utils.create_cron_job import create_cron_job
from cpat_api.modules.administracion.utils.date_generator import month_number
from cpat_api.modules.administracion.utils.logger import logger_decorator
from cpat_api.modules.administracion.utils.period_overlap import overlap_forbidden_message
from cpat_api.modules.administracion.utils.responses_factory import ResponseFactory
from cpat_api.modules.administracion.utils.queries import Queries

from cpat_api.modules.administracion.scripts.code_generator import close_period


class DBPeriodsManager(BaseDBMaganer):
    def __init__(self):
        self.queries = Queries()
        self.dateformat = '%Y-%m-%dT%H:%M'
        self.dateformat_specific = '%Y-%m-%d %H:%M:%S'
        self.tzone = 'Chile/Continental'

    @logger_decorator
    def get(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo para listar periodos en la BD
        """
        one = False
        if kwargs.get('period_id'):
            if 'oaes' in kwargs['path']:
                cursor.execute(self.queries.get_period_oaes_query(kwargs['period_id']))
                response = cursor.fetchall()
            else:
                one = True
                cursor.execute(self.queries.select_query(
                    table=self.queries.periods,
                    where=[self.queries.periods.id==kwargs['period_id']],
                    order_by={'id': Order.desc}
                ))
                response = cursor.fetchone()
            if not response:
                return ResponseFactory.not_found(key='periodo_id', 
                    message=f'No existe el periodo con id {kwargs["period_id"]}.')
        else:
            cursor.execute(self.queries.select_query(
                table=self.queries.periods,
                where=[],
                order_by={'fecha_inicio': Order.desc}
            ))
            response = cursor.fetchall()
        if one:
            cursor.execute(self.queries.select_query(
                table=self.queries.disabled_questions,
                select=(self.queries.disabled_questions.pregunta_id),
                where=[self.queries.disabled_questions.periodo_id==kwargs["period_id"]]
            ))
            response['preguntas_deshabilitadas'] = [value['pregunta_id'] for value in cursor.fetchall()]
            return response, 200
        return {'Items': response}, 200

    @logger_decorator
    def post(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo para crear periodos en la BD
        """
        response, status_code = self._date_validator(
            cursor=cursor,
            start_date=kwargs['body']['fecha_inicio'],
            end_date=kwargs['body']['fecha_fin']
        )
        if status_code != 200:
            return response, status_code
        cursor.execute(self.queries.insert_query(
            table=self.queries.periods,
            columns=('nombre', 'fecha_inicio', 'fecha_fin', 'habilitado', 'transacciones', 'creador', 'excepcion', 'descripcion', 'perfil_cierre','nivel_notificacion'),
            values=(kwargs['body']['nombre'], kwargs['body']['fecha_inicio'], kwargs['body']['fecha_fin'], 
                True, kwargs['body']['transacciones'], kwargs['headers']['rut'], kwargs['body']['excepcion'], 
                kwargs['body'].get('descripcion'), kwargs['body'].get('perfil_cierre'), kwargs['body'].get('nivel_notificacion')),
            returning=True
        ))
        created_period = cursor.fetchone()
        self.id_period_created = created_period['id'] # Para Audit
        #create_cron_job(datetime.strptime(kwargs['body']['fecha_fin'], self.dateformat), created_period['id'])
        cursor.execute(self.queries.select_query(
            table=self.queries.oaes,
            where=[self.queries.oaes.vigente == True]
        ))
        cursor.execute(self.queries.insert_many_query(
            table=self.queries.periods_oaes,
            columns=('periodo_id', 'oae_id', 'habilitado', 'estado'),
            values=[(created_period['id'], oae['id'], True, 1) for oae in cursor.fetchall()]
        ))
        if kwargs['body'].get('preguntas_deshabilitadas'):
            cursor.execute(self.queries.insert_many_query(
                table=self.queries.disabled_questions,
                columns=('periodo_id', 'pregunta_id'),
                values=[(created_period['id'], question) for question in kwargs['body']['preguntas_deshabilitadas']]
            ))
        self.profile_mails = self.get_profile_mails(cursor=cursor,
                                                    profile_id= kwargs['body'].get('perfil_cierre'),
                                                    oae_id=kwargs['headers'].get('oae'),
                                                    queries=self.queries)
        return created_period, 200

    @logger_decorator
    def patch(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo para abrir y cerrar el estado de un periodo para una OAE
        """
        response, status_code = self._check_open_period(cursor=cursor)
        if status_code != 200:
            return response, status_code
        response, status_code = self._check_period_exists(cursor=cursor, period_id=kwargs["period_id"])
        if status_code != 200:
            return response, status_code
        response, status_code = self._check_oae(cursor=cursor, oae_id=kwargs['body']['oae_id'], period_id=kwargs["period_id"])
        if status_code != 200:
            return response, status_code
        if not kwargs['body']['habilitado'] and kwargs['body']['estado'] != 3:
            is_aoe_with_pas_complete = self._is_oae_with_all_PA_complete(cursor, kwargs["body"]["oae_id"])
            if not is_aoe_with_pas_complete:
                return ResponseFactory.not_allowed(
                    key='message',
                    message='Para cerrar el periodo debe completar todos los registros.'
                )
        profile = self._get_user_profile(cursor=cursor, headers=kwargs['headers'])
        if not response['habilitado'] and profile['perfil_id'] != 1:
            return ResponseFactory.not_allowed(
                key='fecha_cierre',
                message='El periodo para la OAE se encuentra cerrado.'
            )
        kwargs['body']['habilitado'], end_date = self._get_availability_and_end_date(kwargs["body"]["estado"])
        try:
            cursor.execute(self.queries.update_query(
                table=self.queries.periods_oaes,
                values=[(self.queries.periods_oaes.habilitado, kwargs['body']['habilitado']),
                    (self.queries.periods_oaes.estado, kwargs['body']['estado']),
                    (self.queries.periods_oaes.fecha_cierre, end_date)],
                where=[self.queries.periods_oaes.periodo_id==kwargs['period_id'],
                    self.queries.periods_oaes.oae_id==kwargs['body']['oae_id']],
                returning=True
            ))
        except psycopg2.errors.ForeignKeyViolation:
            return ResponseFactory.not_found(
                key='estado',
                message=f'No existe el id de estado {kwargs["body"]["estado"]}'
            )
        if not response['habilitado']:
            cursor.execute(self.queries.update_query(
                table=self.queries.periods,
                values=[(self.queries.periods.excepcion, True)],
                where=[self.queries.periods.id==kwargs['period_id']]
            ))
        self.autoridad_inst_mails = self.get_profile_mails(
            cursor=cursor,
            profile_id=3,
            oae_id=kwargs['body']['oae_id'],
            queries=self.queries
        )
        self.ctd_mails = self.get_profile_mails(
            cursor=cursor,
            profile_id=2,
            oae_id=kwargs['body']['oae_id'],
            queries=self.queries
        )
        self.editors_mails = self.get_profile_mails(
            cursor=cursor,
            profile_id=4,
            oae_id=kwargs['body']['oae_id'],
            queries=self.queries
        )
        self.oae_name = self._get_oae_name(cursor=cursor, oae_id=kwargs['body']['oae_id'])
        self.oae_current_period_month_name = self._get_current_period_month_name(
            cursor=cursor,
            oae_id=kwargs['body']['oae_id'],
            period_id=kwargs['period_id']
        )
        return cursor.fetchone(), status_code
    
    def _check_open_period(self, cursor:object) -> tuple:
        today = datetime.now(pytz.timezone(self.tzone)).strftime(self.dateformat_specific)
        cursor.execute(self.queries.select_query(
            table=self.queries.periods,
            where=[self.queries.periods.fecha_fin>=today,
                self.queries.periods.fecha_inicio<=today]
        ))
        if cursor.fetchone():
            return {}, 200
        return ResponseFactory.not_allowed(
            key='periodo_abierto',
            message='No se puede realizar la acción porque no existe un período abierto.'
        ), 401

    def _get_current_period_month_name(self, cursor, oae_id, period_id):
        MONTHS_MAP = {
            'January': 'enero', 'February': 'febrero',
            'March': 'marzo', 'April': 'abril',
            'May': 'mayo', 'June': 'junio',
            'July': 'julio', 'August': 'agosto',
            'September': 'septiembre', 'October': 'octubre',
            'November': 'noviembre', 'December': 'diciembre'
        }
        cursor.execute(self.queries.select_query(
            table=self.queries.periods,
            where=[(self.queries.periods.id==period_id)]
            )
        )
        f_inicio = cursor.fetchone()['fecha_inicio']

        month_name = f_inicio.strftime("%B")
        nombre_mes = MONTHS_MAP[month_name]
        return nombre_mes

    def _get_oae_name(self, cursor, oae_id):
        cursor.execute(self.queries.select_query(
            table=self.queries.oaes,
            where=[self.queries.oaes.id==oae_id]
        ))
        return cursor.fetchone()['descripcion']

    def _get_availability_and_end_date(self, status):
        availability = True
        end_date = None
        if status in [4, 5, 7]:
            availability = False
            end_date = datetime.now(pytz.timezone(self.tzone)).strftime(self.dateformat_specific)
        return availability, end_date

    @logger_decorator
    def _check_oae(self, cursor, oae_id, period_id):
        cursor.execute(self.queries.select_query(
            table=self.queries.oaes, 
            where=[self.queries.oaes.id==oae_id]
        ))
        if not cursor.fetchone():
            return ResponseFactory.not_found(key='oae_id', message=f'No existe la institucion con el id {oae_id}.')
        cursor.execute(self.queries.select_query(
            table=self.queries.periods_oaes,
            where=[self.queries.periods_oaes.periodo_id==period_id,
                self.queries.periods_oaes.oae_id==oae_id]
        ))
        status = cursor.fetchone()
        if not status:
            return ResponseFactory.not_found(key='oae_id', 
                message=f'No existe la institucion con el id {oae_id} dentro del periodo {period_id}.')
        return status, 200
        
    @logger_decorator
    def _get_user_profile(self, cursor, headers):
        cursor.execute(self.queries.select_query(
            table=self.queries.users_inst_prof,
            where=[(self.queries.users_inst_prof.rut==headers['rut']),
                (self.queries.users_inst_prof.oae_id==headers['oae'])],
            order_by={'perfil_id': Order.asc}
        ))
        return cursor.fetchone()

    @logger_decorator
    def put(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo para modificar el estado de un periodo en la BD
        """
        response, status_code = self._check_period_exists(cursor=cursor, period_id=kwargs['period_id'])
        if status_code != 200:
            return response, status_code
        period = response
        response, status_code = self._date_validator(
            cursor=cursor,
            start_date=kwargs['body']['fecha_inicio'],
            end_date=kwargs['body']['fecha_fin'],
            period_id=response['id']
        )
        if status_code != 200:
            return response, status_code
        cursor.execute(self.queries.delete_query(
            table=self.queries.disabled_questions,
            where=[self.queries.disabled_questions.periodo_id==kwargs['period_id']]
        ))
        if kwargs['body'].get('preguntas_deshabilitadas'):
            cursor.execute(self.queries.insert_many_query(
                table=self.queries.disabled_questions,
                columns=('periodo_id', 'pregunta_id'),
                values=[(kwargs['period_id'], question) for question in kwargs['body']['preguntas_deshabilitadas']]
            ))
        cursor.execute(self.queries.update_query(
            table=self.queries.periods,
            values=[(self.queries.periods.nombre, kwargs['body'].get('nombre')),
                (self.queries.periods.fecha_inicio, kwargs['body'].get('fecha_inicio')),
                (self.queries.periods.fecha_fin, kwargs['body'].get('fecha_fin')),
                (self.queries.periods.transacciones, kwargs['body'].get('transacciones')),
                (self.queries.periods.perfil_cierre, kwargs['body'].get('perfil_cierre')),
                (self.queries.periods.nivel_notificacion, kwargs['body'].get('nivel_notificacion'))],
            where=[self.queries.periods.id==kwargs['period_id']],
            returning=True
        ))
        #if kwargs['body'].get('fecha_fin') and str(period['fecha_fin'])[:16] != kwargs['body']['fecha_fin'].replace('T', ' '):
            #create_cron_job(datetime.strptime(kwargs['body']['fecha_fin'], self.dateformat), kwargs['period_id'])
        return cursor.fetchone(), 200

    @logger_decorator
    def delete(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo para modificar el estado de un periodo en la BD
        """
        response, status_code = self._check_period_exists(cursor=cursor, period_id=kwargs['period_id'])
        if status_code != 200:
            return response, status_code
        today = datetime.now(pytz.timezone(self.tzone)).strftime(self.dateformat_specific)
        if response['fecha_inicio'] < datetime.strptime(today, self.dateformat_specific) < response['fecha_fin']:
            return ResponseFactory.forbidden(
                key='periodo_id',
                message='El periodo que esta intentando eliminar no es un periodo futuro.'
            )
        if not response['habilitado']:
            return ResponseFactory.forbidden(key='habilitado', message='El periodo ya se encuentra cerrado.')
        cursor.execute(self.queries.delete_query(
            table=self.queries.disabled_questions,
            where=[self.queries.disabled_questions.periodo_id==response['id']]
        ))
        cursor.execute(self.queries.delete_query(
            table=self.queries.periods_oaes,
            where=[self.queries.periods_oaes.periodo_id==response['id']]
        ))
        cursor.execute(self.queries.delete_query(
            table=self.queries.periods,
            where=[self.queries.periods.id==response['id']]
        ))
        return [], 204

    @logger_decorator
    def _check_period_exists(self, cursor, period_id):
        cursor.execute(self.queries.select_query(
            table=self.queries.periods,
            where=[self.queries.periods.id==period_id]
        ))
        response, status_code = cursor.fetchone(), 200
        if not response:
            return ResponseFactory.not_found(key='periodo_id', 
                message=f'No existe el periodo con id {period_id}.')
        return response, status_code

    @logger_decorator
    def _date_validator(self, cursor: object, start_date: str, end_date: str, period_id: int = None) -> tuple:
        for date in [start_date, end_date]:
            try:
                datetime.strptime(date, self.dateformat)
            except ValueError:
                return {'fechas': ['El formato de fechas es incorrecto, debe ser: "%Y-%m-%dT%H:%M" (ej: 2023-01-01T10:00)']}, 400
        cursor.execute(self.queries.select_query(
            table=self.queries.periods,
            where=[((self.queries.periods.fecha_inicio<=start_date) & (self.queries.periods.fecha_fin>=start_date)) |
                ((self.queries.periods.fecha_inicio<=end_date) & (self.queries.periods.fecha_fin>=end_date)) |
                ((self.queries.periods.fecha_inicio>=start_date) & (self.queries.periods.fecha_fin<=end_date))]
        ))
        periods = cursor.fetchall()
        exclude_id = None
        if period_id is not None:
            try:
                exclude_id = int(period_id)
            except (TypeError, ValueError):
                exclude_id = period_id
        periods = [period for period in periods if period['id'] != exclude_id]
        if periods:
            return ResponseFactory.forbidden(
                key='fechas',
                message=overlap_forbidden_message(periods)
            )
        return {}, 200
    
    @logger_decorator
    def _is_oae_with_all_PA_complete(self, cursor, oae_id: int) -> bool:
        """
        Verifica si la OAE tiene todos los procedimientos administrativos completos
        """
        try:
            cursor.execute(self.queries.select_query(
                table=self.queries.admin_procedures, select=fn.Count('*'),
                where=[
                    (self.queries.admin_procedures.estado.like('Completado')),
                    (self.queries.admin_procedures.id_institucion == oae_id)
                ]
            ))
            result_completos = cursor.fetchall()

            cursor.execute(self.queries.select_query(
                table=self.queries.admin_procedures,
                select=fn.Count('*'),
                where=[
                    (self.queries.admin_procedures.estado.isin(['Completado', 'Pendiente'])),
                    (self.queries.admin_procedures.id_institucion == oae_id)]
            ))
            result_total = cursor.fetchall()
            logging.info(f'Count - PA completados: {result_completos[0]["count"]}')
            logging.info(f'Count - PA completados y pendientes: {result_total[0]["count"]}')
            
            if result_total[0]['count'] == 0:
                logging.info('count de PA - No existen PA asociados a la institucion')
                return False
            
            return result_total[0]['count'] == result_completos[0]['count']
        except Exception:
            logging.exception('Error al consultar procedimientos administrativos')
            return False

    @logger_decorator
    def actualiza_periodo_job_id(self, periodo, job_id, job_id_cierre) -> tuple:
        from db_connector.connector import DbConnector
        with DbConnector() as cursor:
            query = self.queries.update_query(
                table=self.queries.periods,
                values=[(self.queries.periods.tarea_id_apertura, job_id),
                        (self.queries.periods.tarea_id_cierre, job_id_cierre)],
                where=[self.queries.periods.id == periodo],
                returning=True
            )
            cursor.execute(query)
            resultado = cursor.fetchone()
        return resultado, 200

    def obtiene_periodo_por_id(self, periodo_id):
        from db_connector.connector import DbConnector
        with DbConnector() as cursor:
            cursor.execute(self.queries.select_query(
                table=self.queries.periods,
                where=[self.queries.periods.id == periodo_id]
            ))
            resultado = cursor.fetchone()
        return resultado

    def valida_modificacion_periodo(self, periodo_id, fecha_inicio):
        fecha_inicio = datetime.strptime(fecha_inicio, "%Y-%m-%dT%H:%M")
        fecha_actual = datetime.now(pytz.timezone(self.tzone)).strftime(self.dateformat_specific)
        fecha_actual = datetime.strptime(fecha_actual, self.dateformat_specific)

        from db_connector.connector import DbConnector
        with DbConnector() as cursor:
            cursor.execute(self.queries.select_query(
                table=self.queries.periods,
                where=[self.queries.periods.id == periodo_id]
            ))
            resultado = cursor.fetchone()
            fecha_inicio_periodo = resultado['fecha_inicio']

        if(fecha_inicio == fecha_inicio_periodo):
            return True, False, ""
        elif fecha_inicio < fecha_actual:
            return False, False, "La fecha de inicio no puede ser menor a la fecha actual."
        else:
            return True, True, ""

class ComplianceStatus(BaseDBMaganer):
    def __init__(self):
        self.queries = Queries()
        self.tzone = 'Chile/Continental'
        self.dateformat_specific = '%Y-%m-%d %H:%M:%S'

    @logger_decorator
    def get(self, cursor: object, **kwargs) -> tuple:

        logging.info('metedo usado desde Home para mostrar cumplimiento')

        cursor.execute(self.queries.get_compliance_status(oae_id=kwargs['headers']['oae']))
        Compliance = cursor.fetchone()
        return Compliance, 200


class PeriodStatus(BaseDBMaganer):
    def __init__(self):
        self.queries = Queries()
        self.tzone = 'Chile/Continental'
        self.dateformat_specific = '%Y-%m-%d %H:%M:%S'

    @logger_decorator
    def get(self, cursor: object, **kwargs) -> tuple:

        logging.info('metedo usado desde aracterización')

        logging.info(self.queries.select_query(table=self.queries.oaes, where=[self.queries.oaes.id==kwargs['params']['oae_id']]))

        cursor.execute(self.queries.select_query(
            table=self.queries.oaes, 
            where=[self.queries.oaes.id==kwargs['params']['oae_id']]
        ))
        if not cursor.fetchone():
            return ResponseFactory.not_found(key='oae_id', message=f'No existe la institucion con el id {kwargs["params"]["oae_id"]}.')
        today = datetime.now(pytz.timezone(self.tzone)).strftime(self.dateformat_specific)

        logging.info('Query de periodo')
        logging.info(self.queries.get_period(date=today))

        cursor.execute(self.queries.get_period(date=today))
        period_id = cursor.fetchone()
        cursor.execute(self.queries.select_query(
            table=self.queries.periods_oaes,
            where=[self.queries.periods_oaes.oae_id == kwargs['params']['oae_id'],
                   self.queries.periods_oaes.periodo_id == period_id.get('periodo_id')]
        ))
        periodo_oae = cursor.fetchone()
        #logging.info(periodo_oae)
        logging.info(f"Habilitado: {periodo_oae.get('habilitado')}")
        if not period_id \
            or (period_id.get('fecha_fin') < datetime.strptime(today, self.dateformat_specific)
                and not period_id.get('excepcion')) \
            or (period_id.get('excepcion') and not periodo_oae.get('habilitado')):
            return {
                'periodo_abierto': False,
                'periodo_id': None,
                'habilitado': False,
                'caracterizacion_completado': False, 
                'transacciones': False, 
                'transacciones_completado': False
            }, 200
        cursor.execute(self.queries.get_period_oae_status(
            period_id=period_id['periodo_id'], oae_id=kwargs["params"]["oae_id"]))
        result = cursor.fetchone()
        try:
            if kwargs["headers"]["perfil"] == '2':
                cursor.execute(self.queries.update_query(
                    table=self.queries.users_inst_prof, 
                    values=[(self.queries.users_inst_prof.primer_ingreso, False)],
                    where=[self.queries.users_inst_prof.rut==kwargs['rut'],
                        self.queries.users_inst_prof.oae_id==kwargs["headers"]["oae"],
                        self.queries.users_inst_prof.perfil_id==kwargs["headers"]["perfil"]]
                ))
        except KeyError:
            logging.info('Llamado desde otro pod.')
        period_id.update(result)
        period_id.update({
            "transacciones_completado": self.validate_transactions_procedures(cursor, kwargs["params"]["oae_id"]),
            "caracterizacion_completado": self._is_oae_with_all_PA_complete(cursor, kwargs["params"]["oae_id"])
        })
        if kwargs['params']['modulo'] == 'transacciones':
            period_id['periodo_abierto'] = True if period_id['transacciones'] and result['habilitado'] else False
            logging.info(f'Return del perido 1 {period_id}')
            return period_id, 200
        cursor.execute(self.queries.available_questions_query(period_id=period_id['periodo_id']))
        period_id.update({
            'preguntas_habilitadas': [question_id['id_pregunta'] for question_id in cursor.fetchall()] if result['habilitado'] else []
        })

        try:
            if period_id['perfil_cierre'] == 1:
                cursor.execute(self.queries.get_compliance_status(oae_id=kwargs['params']['oae_id']))
                data = cursor.fetchone()
                if not data:
                    period_id.update({"perfil_cierre": 3})
                else:
                    period_id.update({"perfil_cierre": 2})
                logging.info(data)
            if period_id['estado_id'] == 2:
                period_id.update({"habilitado": False})
        except Exception as e:
            logging.info(e)

        logging.info(f'Return del perido 2 {period_id}')

        return period_id, 200
    
    @logger_decorator
    def validate_transactions_procedures(self, cursor, oae_id):
        """
        Servicio que valida si están completas las transacciones para el año en curso
        """
        transactions = Transactions(cursor)
        
        resultado = transactions.validate_pa_pending(oae_id)
        if resultado != 0:
            logging.info(f'Caso False de Resultado de Transacciones')   
            return False
        
        archivo = transactions.validate_trx_file(oae_id)

        if archivo == 0:
            logging.info(f'Caso False de Archivo de Transacciones')
            return False
        
        cantidad_pa = transactions.count_procedures_trx(oae_id)
        logging.info(f'Cantidad de pa: {cantidad_pa}')   
        cantidad_trx = transactions.count_transactions(oae_id)
        logging.info(f'Cantidad de transacciones: {cantidad_trx}')
        cantidad_columas = month_number()
        logging.info(f'Cantidad de columnas: {cantidad_columas}')
        cantidad_pa_canales = cantidad_pa * cantidad_columas
        if cantidad_pa_canales == cantidad_trx:
            return True
        return False
        
    @logger_decorator
    def _is_oae_with_all_PA_complete(self, cursor, oae_id: int) -> bool:
        """
        Verifica si la OAE tiene todos los procedimientos administrativos completos
        """
        try:
            cursor.execute(self.queries.select_query(
                table=self.queries.admin_procedures,
                select=fn.Count('*'),
                where=[
                    (self.queries.admin_procedures.estado.isin(['Completado', 'Pendiente'])),
                    (self.queries.admin_procedures.id_institucion == oae_id)]
            ))
            result_total = cursor.fetchall()

            if result_total[0]['count'] == 0:
                logging.info('count de PA - No existen PA asociados a la institucion')
                return False

            cursor.execute(self.queries.select_query(
                table=self.queries.admin_procedures,
                select=fn.Count('*'),
                where=[
                    (self.queries.admin_procedures.estado.like('Completado')),
                    (self.queries.admin_procedures.id_institucion == oae_id)]
            ))
            result_completos = cursor.fetchall()
            logging.info(f'Count - PA completados y pendientes: {result_total[0]["count"]}')
            logging.info(f'Count - PA completados: {result_completos[0]["count"]}')
            return result_total[0]['count'] == result_completos[0]['count']
        except Exception:
            logging.exception('Error al consultar procedimientos administrativos')
            return False