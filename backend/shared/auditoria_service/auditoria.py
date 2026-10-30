import logging
from backend.shared.db_connector.connector import DbConnector
from pypika import Query, Schema, Table, JoinType, Order, functions as fn
from psycopg2.errors import UniqueViolation, NotNullViolation, InvalidTextRepresentation


class AuditException(Exception):
    pass


class Auditoria:
    def save_audit_register(self, body):
        logging.info(f'Entrando al metodo "save_audit_register" de la clase "{self.__class__.__name__}".')
        logging.info(f'Valor del parametro "body": {body}')

        if body["seccion"] in ["transacciones/archivo/leer", "transacciones/archivo/borrar"]:
            body["institucion_id"] = body["registro_afectado"]
            body["registro_afectado"] = None
            logging.info(f'Valor del parametro "body" para /transacciones/archivo/: {body}')

        query = (
            Query.into(Table("auditoria", "cpat"))
            .columns(
                "usuario_id",
                "institucion_id",
                "seccion",
                "periodo_id",
                "registro_afectado",
                "detalle",
                "direccion_ip",
                "fecha_creacion",
            )
            .insert(
                body["usuario_id"],
                body["institucion_id"],
                body["seccion"],
                body["periodo_id"],
                body["registro_afectado"],
                body["detalle"],
                body["direccion_ip"],
                body["fecha_creacion"],
            )
        )

        logging.info(query.get_sql())
        with DbConnector() as cursor:
            try:
                cursor.execute(query.get_sql())
                logging.debug("Registro guardado")
            except UniqueViolation:
                logging.error("Error al almacenar el registro de auditoria por duplicidad de datos")
                raise AuditException("Registro duplicado")
            except NotNullViolation:
                logging.error("Se ha proporcionado un valor nulo, lo cual no está permitido")
                raise AuditException("Registro contiene valores nulos")
            except InvalidTextRepresentation:
                logging.error("Error de representación de texto inválido")
                raise AuditException("Error de representación de texto inválido")
            except Exception as e:
                logging.exception(f"Error al almacenar el registro de auditoria en la base de datos, {e}")
                raise AuditException("Error al almacenar el registro en la base de datos")
