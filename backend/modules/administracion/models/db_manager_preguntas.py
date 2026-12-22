from datetime import datetime
from zoneinfo import ZoneInfo

from backend.modules.administracion.models.base_db_manager import BaseDBMaganer
from backend.modules.administracion.utils.logger import logger_decorator
from backend.modules.administracion.utils.queries import Queries
from backend.modules.administracion.utils.responses_factory import ResponseFactory

ZONA_CHILE = ZoneInfo("America/Santiago")


class DBPreguntasManager(BaseDBMaganer):
    def __init__(self):
        self.queries = Queries()

    @logger_decorator
    def get(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo para listar preguntas
        """

        if kwargs.get("id"):
            cursor.execute(self.queries.get_preguntas(kwargs["id"]))
            response = cursor.fetchone()
            if not response:
                return ResponseFactory.not_found(key="id", message=f"No existe la pregunta para el id {kwargs['id']}.")

        else:
            cursor.execute(self.queries.get_preguntas())
            response = {"Items": cursor.fetchall()}

        return response, 200

    @logger_decorator
    def put(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo para actualizar preguntas en la BD
        """
        id_pregunta = kwargs["id_pregunta"]
        body = kwargs["body"]
        cursor.execute(
            self.queries.update_query(
                table=self.queries.questions,
                values=[
                    (self.queries.questions.pregunta, body["pregunta"]),
                    (self.queries.questions.tooltip_descripcion, body["tooltip_descripcion"]),
                    (self.queries.questions.descripcion_api, body["descripcion_api"]),
                    (self.queries.questions.activo, body["activo"]),
                    (
                        self.queries.questions.fecha_actualizacion,
                        datetime.now(ZONA_CHILE).strftime("%Y-%m-%d %H:%M:%S"),
                    ),
                ],
                where=[
                    self.queries.questions.id_pregunta == id_pregunta,
                ],
                returning=True,
            )
        )
        resultado = cursor.fetchone()
        if not resultado:
            return ResponseFactory.not_found(key="id", message=f"No existe la pregunta para el id {id_pregunta}.")

        cursor.execute(self.queries.get_preguntas(id_pregunta))
        return cursor.fetchone(), 200
