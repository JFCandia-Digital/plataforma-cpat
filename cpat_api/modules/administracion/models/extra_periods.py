import logging
import json
from pypika import Schema, PostgreSQLQuery as Query, functions as fn, JoinType, Case

from cpat_api.modules.administracion.utils.date_generator import generate_date
from cpat_api.modules.administracion.utils.logger import logger_decorator


class Transactions:
    error_query = 'Error al ejecutar la query'

    def __init__(self, cursor):
        self.cpat = Schema('cpat') 
        self.transactions_table = self.cpat.transacciones
        self.procedures_table = self.cpat.procedimiento_administrativo
        self.responses_table = self.cpat.respuestas
        self.transactions_file = self.cpat.archivo_transacciones
        self.cursor = cursor

    @logger_decorator
    def count_procedures_trx(self, oae: int):
        """
        Metodo para consultar la cantidad de PA Completados y sus canales asociados para una Institucion en la base de datos
        """
        pregunta = 27
        try:
            query_select = Query.from_(self.procedures_table).select(
                self.procedures_table.codigo_procedimiento)\
                .join(self.responses_table).on(self.procedures_table.id == self.responses_table.id_procedimiento)\
                .where(
                (self.procedures_table.id_institucion == oae) &
                (self.responses_table.id_pregunta == pregunta) &
                (self.procedures_table.estado.isin(['Completado'])) &
                (self.procedures_table.codigo_procedimiento.isnotnull())
            )
            count_query = Query.from_(query_select).select(fn.Count("*").as_("total_procedimientos")).get_sql()
            self.cursor.execute(count_query)
            response = self.cursor.fetchall()
            result_list = [dict(row) for row in response]  
            row = result_list[0]
            if response:
                logging.debug(f'El total de procedimientos para la oae {oae} es {row["total_procedimientos"]}')
                return row['total_procedimientos']
        except Exception as e:
            logging.exception(self.error_query % str(e))
            return self.error_query
        
    @logger_decorator
    def count_transactions(self, oae: int):
        """
        Metodo para consultar la cantidad de transacciones activas de una oae
        """
        year = generate_date()
        try:
            query_select = Query.from_(self.transactions_table).select(
                self.transactions_table.codigo_procedimiento
            ).join(self.responses_table, JoinType.left).on(
                (self.responses_table.id_procedimiento == self.transactions_table.id_procedimiento) &
                (self.responses_table.id_alternativa == Case()
                    .when(self.transactions_table.canal == 1, 98)
                    .when(self.transactions_table.canal == 2, 99)
                    .when(self.transactions_table.canal == 3, 100)
                    .when(self.transactions_table.canal == 4, 101))
            ).join(self.procedures_table, JoinType.left).on(
                self.procedures_table.id == self.transactions_table.id_procedimiento
            ).where(
                (self.transactions_table.oae == oae) &
                (self.responses_table.id_pregunta == 27) &
                (self.transactions_table.anio == year)&
                (self.procedures_table.estado.isin(['Completado']))
            )

            count_query = Query.from_(query_select).select(fn.Count("*").as_("total_transacciones")).get_sql()
            self.cursor.execute(count_query)
            response = self.cursor.fetchall()
            logging.info(response)
            total_trx = response[0]['total_transacciones']
            if response:
                logging.debug(f'El total de transacciones para la oae {oae} es {total_trx}')
                return total_trx
        except Exception as e:
            logging.exception(self.error_query % str(e))
            return self.error_query, 500

    @logger_decorator
    def validate_pa_pending(self, oae: int):
        """
        Metodo para consultar si existen PA en estado pendiente para una oae
        """

        try:
            query_select = Query.from_(self.procedures_table).select(
                                        self.procedures_table.codigo_procedimiento)\
                                        .where(
                                        (self.procedures_table.id_institucion == oae) &
                                        (self.procedures_table.estado.isin(['Pendiente'])) &
                                        (self.procedures_table.codigo_procedimiento.isnotnull())
                                    )                                                            
            count_query = Query.from_(query_select).select(fn.Count("*").as_("procedimientos_pendientes")).get_sql()                                                                                                  
            self.cursor.execute(count_query)
            response = self.cursor.fetchall()
            
            logging.info(response)        
            pa_pendientes = response[0]['procedimientos_pendientes']
            if response:
                logging.debug(f'Existen {pa_pendientes} PA pendientes para la institucion {oae}')
                return pa_pendientes
        except Exception as e:
            logging.exception(self.error_query % str(e))
            return self.error_query, 500

    @logger_decorator
    def validate_trx_file(self, oae: int):
        """
        Metodo para consultar si el archivo de transacciones para una oae se encuentra cargado 
        """

        try:
            query_select = Query.from_(self.transactions_file).select(
                                        self.transactions_file.oae)\
                                        .where(
                                        (self.transactions_file.oae == oae)
                                    )                                                            
            count_query = Query.from_(query_select).select(fn.Count("*").as_("file_trx")).get_sql()                                                                                                  
            self.cursor.execute(count_query)
            response = self.cursor.fetchall()
            result = response[0]['file_trx']
            return result
        
        except Exception:
            logging.exception(self.error_query)
            return self.error_query, 500        