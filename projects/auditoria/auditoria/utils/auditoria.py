from db_connector.connector import DbConnector
from utils.detail_builder import (
    _build_caracterizacion_detail,
    _build_admin_create_user_detail,
    _build_admin_periods_modify_detail,
    _build_admin_periods_create_detail,
    )
from psycopg2.errors import UniqueViolation, NotNullViolation, InvalidTextRepresentation
from pypika import Query, Schema, Table, JoinType, Order, functions as fn
import logging
from models.validate import ValidateQueryStringFilter, ValidateQueryStringPagination
from utils.fechas import decrease_date, increase_date

logger = logging.getLogger(__name__)


class AuditException(Exception):
    pass

class Auditoria:

    def __init__(self):      
        self.cpat = Schema('cpat')
        self.audit_table = self.cpat.auditoria  
        self.users_table = self.cpat.usuarios
        self.institutions_table = self.cpat.instituciones
        self.periods_table = self.cpat.periodos
        self.procedimientos_table = self.cpat.procedimiento_administrativo
        self.error_sql = 'Error al ejecutar la consulta SQL: %s'
        self.FIELDS_MAP = {
        'oae_id' : 'institucion_id',
        'registro_id': 'id'
        }

    def read_audit_register(self, filtro: ValidateQueryStringFilter, paginacion: ValidateQueryStringPagination, order_by: str = 'id', order_dir: str = 'asc') -> dict:
        """
        Metodo para leer los registros de auditoria desde la base de datos.

        :param filtro: Filter parameters.
        :param paginacion: Pagination parameters.
        :param order_by: Column by which the results should be ordered (default is 'id').
        :param order_dir: Order direction ('asc' or 'desc', default is 'asc').

        :return: A dictionary containing the count of records and the data.
        """
    
        logger.debug(f'Entrando al metodo "read_audit_register" de la clase "{self.__class__.__name__}".')
        logger.debug('Parametros recibidos:')
        logger.debug(f'filtro: {filtro}')
        logger.debug(f'paginacion: {paginacion}')
        
        query_select = Query.from_(self.audit_table)\
            .select(
                self.audit_table.id,
                self.institutions_table.descripcion.as_('institucion'),
                self.audit_table.seccion,
                (fn.Coalesce(self.procedimientos_table.codigo_procedimiento, fn.Cast(self.audit_table.registro_afectado, 'varchar')).as_('registro_afectado')),
                self.audit_table.direccion_ip,
                self.audit_table.fecha_creacion
            )\
            .join(self.institutions_table, JoinType.left).on(self.audit_table.institucion_id == self.institutions_table.id)\
            .join(self.procedimientos_table, JoinType.left).on(self.audit_table.registro_afectado == self.procedimientos_table.id)
        

        # Set default order if invalid values are provided
        if order_dir.lower() not in ['asc', 'desc']:
            logger.warning(f'Valor de orden invalido: {order_dir}. Se establece el valor por defecto "asc".')
            order_dir = 'asc'

        order_by_direction = Order.asc if order_dir.lower() == 'asc' else Order.desc

        # Get the corresponding table field based on the order_by parameter
        order_field = getattr(self.audit_table, order_by, None)

        # If order_field is None, use the default order field (self.audit_table.id)
        if order_field is None:
            logger.warning(f'Columna de orden "{order_by}" no encontrada. Se establece la columna por defecto "id".')
            order_field = self.audit_table.id


        # Filtro dinámico + Regla de fecha:
        query_select = self.filter_query(query_select, filtro)

        # Variable para paginacion
        largo = len(paginacion)
        page_size = paginacion['regs_pagina']

        # Si el largo es uno, no se ha proporcionado el valor: ultimo_registro
        if largo == 1:
            offset = 0
        else:
            offset = paginacion['ultimo_reg']


        with DbConnector() as cursor:
            try:
                # Cantidad de registros
                count_query = Query.from_(query_select).select(fn.Count("*").as_("cantidad_registros"))                                                                                                  
                cursor.execute(count_query.get_sql())
                count_result_query = cursor.fetchall()
                count_register = [dict(row) for row in count_result_query]  
                count = count_register[0]

                # Si la cantidad de registros es menor o igual a 5, se deja el offset en 0
                if count['cantidad_registros'] <= 5:
                    offset = 0

                # Query de paginacion - limit corresponde a la cantidad de registros a consultar 
                # Offset especifica desde qué fila se deben comenzar a recuperar los resultados
                query_final = (
                    query_select
                    .orderby(order_field, order=order_by_direction)
                    .limit(page_size)
                    .offset(offset)
                )
                logger.info(f'Query a ejecutar en paginacion: {query_final}')

                cursor.execute(query_final.get_sql())
                query_result = cursor.fetchall()
                return {"cantidad": count, "data": query_result}
            
            except Exception as e:
                logger.exception(f'Error al consultar los registros: {e}')
                raise AuditException('Error al solicitar los registros')


    def read_audit_register_detail(self, registro_id):
        """
        Metodo para obtener el detalle de un registro de auditoria en particular.

        :param registro_id: ID del registro de auditoria.

        :return: A dictionary containing the count of records and the data.

        ## Example
        >>> read_audit_register_detail(1)
        [
            {
                "usuario_id": "1-9",
                "nombres": "Juan",
                "apellidos": "Perez",
                "nombre_institucion": "Institucion 1",
                "ministerio_seguimiento": true,
                "direccion_ip": "190.100.100.1",
                "seccion": "caracterizacion/registro/actualizar",
                "periodo": "2020",
                "registro_afectado": "1",
                "detalle": {
                    "id_pregunta": 2,
                    "metadata": {
                        "id_alternativas_escogidas": [10],
                        "texto_libre": "text 1"
                    }
                }
        """
        logger.info(f'Entrando al metodo "read_audit_register_detail" de la clase "{self.__class__.__name__}".')
        logger.info(f'ID de Registro solicitado: {registro_id}')

        # ------------------------------------------------------------
        # Detalle para registro de: 
        # - caracterizacion/registro/actualizar
        # - administracion/usuarios/crear
        # - administracion/periodos/modificar
        # - administracion/periodos/crear
        # - administracion/usuarios/actualizar
        # - administracion/periodos/actualizar

        new_detail = None
        query_check = '''
            SELECT seccion FROM cpat.auditoria WHERE id = %s
            '''
        logger.info(f'Query a ejecutar para verificar el registro: {query_check % registro_id}')
        with DbConnector() as cursor:
            try:
                cursor.execute(query_check, (registro_id,))
                query_result = cursor.fetchone()
            except Exception as e:
                logger.exception(f'Error al consultar el registro: {e}')
                raise AuditException('Error al solicitar el registro')
            
        logger.info(f'El registro de auditoria corresponde a: {query_result}')

        try:

            if query_result is not None and query_result['seccion'] == 'caracterizacion/registro/actualizar':
                logger.info('El ID corresponde a un registro de caracterizacion/registro/actualizar')
                new_detail = _build_caracterizacion_detail(registro_id)
                logger.info(f'El detalle del registro de Caracterizacion es: {new_detail}')

            elif query_result is not None and query_result['seccion'] == 'administracion/usuarios/crear':
                logger.info('El ID corresponde a un registro de administracion/usuarios/crear')
                new_detail = _build_admin_create_user_detail(registro_id)
                logger.info(f'El detalle del registro de Usuarios es: {new_detail}')

            elif query_result is not None and query_result['seccion'] == 'administracion/periodos/modificar':
                logger.info('El ID corresponde a un registro de administracion/periodos/modificar')
                new_detail = _build_admin_periods_modify_detail(registro_id)
                logger.info(f'El detalle del registro de Periodos es: {new_detail}')

            elif query_result is not None and query_result['seccion'] == 'administracion/periodos/crear':
                logger.info('El ID corresponde a un registro de administracion/periodos/crear')
                new_detail = _build_admin_periods_create_detail(registro_id)
                logger.info(f'El detalle del registro de Periodos es: {new_detail}')

            elif query_result is not None and query_result['seccion'] == 'administracion/usuarios/actualizar':
                logger.info('El ID corresponde a un registro de administracion/usuarios/actualizar')
                new_detail = _build_admin_create_user_detail(registro_id)
                logger.info(f'El detalle del registro de Usuarios es: {new_detail}')
            
            elif query_result is not None and query_result['seccion'] == 'administracion/periodos/actualizar':
                logger.info('El ID corresponde a un registro de administracion/periodos/actualizar')
                new_detail = _build_admin_periods_create_detail(registro_id)
                logger.info(f'El detalle del registro de Periodos es: {new_detail}')

        except Exception as e:
            logger.exception(f'Error al consultar el detalle del registro: {e}')
            raise AuditException('Error al solicitar el detalle del registro')

        # ------------------------------------------------------------


        query_select = Query.from_(self.audit_table)\
            .select(
                self.audit_table.usuario_id,
                self.users_table.nombres,
                self.users_table.apellidos,
                self.institutions_table.descripcion.as_('nombre_institucion'),
                self.institutions_table.ministerio_seguimiento,
                self.audit_table.direccion_ip,
                self.audit_table.seccion,
                (fn.Coalesce((self.periods_table.nombre),'Sin Periodo asociado').as_('periodo')),
                (fn.Coalesce(self.procedimientos_table.codigo_procedimiento, fn.Cast(self.audit_table.registro_afectado, 'varchar')).as_('registro_afectado')),
                self.audit_table.detalle,
                self.audit_table.fecha_creacion)\
            .join(self.users_table, JoinType.left).on(self.audit_table.usuario_id == self.users_table.rut)\
            .join(self.institutions_table, JoinType.left).on(self.audit_table.institucion_id == self.institutions_table.id)\
            .join(self.periods_table, JoinType.left).on(self.audit_table.periodo_id == self.periods_table.id)\
            .join(self.procedimientos_table, JoinType.left).on(self.audit_table.registro_afectado == self.procedimientos_table.id)\
            .where(self.audit_table.id == registro_id)
        
        logger.info(f'Query a ejecutar READ: {query_select}')
        
        with DbConnector() as cursor:
            try:
                cursor.execute(query_select.get_sql())
                query_result = cursor.fetchall()
                logger.info(f'El detalle del registro de auditoria es: {query_result}')

                # Si el registro es de caracterizacion/registro/actualizar, se agrega el detalle en 'detalle'
                if new_detail:
                    query_result[0]['detalle'] = new_detail

                logger.info(f'El detalle del registro de auditoria es: {query_result}')

                return query_result
            except Exception:
                logger.error('Error al consultar el registro')


    def filter_section(self):
        """
        Metodo para obtener los diferentes datos de secciones
        """
        logger.info(f'Entrando al metodo "filter_section" de la clase "{self.__class__.__name__}".')
        
        query_select = Query.from_(self.audit_table)\
            .select(self.audit_table.seccion).distinct()\
            .orderby(self.audit_table.seccion, order=Order.asc)
            
        with DbConnector() as cursor:
            try:
                cursor.execute(query_select.get_sql())
                query_result = cursor.fetchall()
                logger.info(f'Los filtros disponibles para seccion corresponden a : {query_result}')
                return query_result
            except Exception:
                logger.error('Error al consultar los filtros para seccion')


    def filter_query(self, query_select, filtro):
        """
        Este método obtiene los filtros que serán añadidos a la query mediante WHERE 
        y para BETWEEN en caso de que se proporcionen los valores fecha_inicio o fecha_fin
        """
        
        for key in filtro:
            logger.info(f'Valor de key {key}')
            val = filtro[key]
            
            if key == 'fecha_inicio':
                fecha_inicio = val
                continue
            if key == 'fecha_fin':
                fecha_fin = val
                continue           
            if val is not None: #Solo las variables que tienen valor.
                logger.info(f'add var: {key} -> {val}')
                #Si el campo no esta en la variable FIELDS_MAP entonces se deja 
                # el nombre de la variable como esta, sino se deja la del mapping
                field = self.FIELDS_MAP[key] if key in self.FIELDS_MAP else key
                query_select = query_select.where( self.audit_table.field(field) == val)

        query = self.date_function(query_select, fecha_inicio, fecha_fin)
        
        return query     



    def date_function(self, query_select, fecha_inicio, fecha_fin):
        
        if fecha_inicio and fecha_fin is None:
            fecha_fin = increase_date(fecha_inicio)
            query_select = query_select.where(self.audit_table.fecha_creacion.between(fecha_inicio, fecha_fin))  
        
        if fecha_inicio is None and fecha_fin:
            fecha_inicio = decrease_date(fecha_fin)
            query_select = query_select.where(self.audit_table.fecha_creacion.between(fecha_inicio, fecha_fin))

        if fecha_inicio and fecha_fin:
            query_select = query_select.where(self.audit_table.fecha_creacion.between(fecha_inicio, fecha_fin))
        
        return query_select