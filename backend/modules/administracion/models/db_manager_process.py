import json
from datetime import datetime, timedelta
import logging
import psycopg2.errors
from pypika import Order, functions as fn
import pytz
from backend.modules.administracion.models.base_db_manager import BaseDBMaganer
from backend.modules.administracion.models.extra_periods import Transactions
from backend.modules.administracion.utils.create_cron_job import create_cron_job
from backend.modules.administracion.utils.date_generator import month_number
from backend.modules.administracion.utils.logger import logger_decorator
from backend.modules.administracion.utils.responses_factory import ResponseFactory
from backend.modules.administracion.utils.queries import Queries


class DBProcessManager(BaseDBMaganer):
    def __init__(self):
        self.queries = Queries()
        self.dateformat = "%Y-%m-%dT%H:%M"
        self.dateformat_specific = "%Y-%m-%d %H:%M:%S"
        self.tzone = "Chile/Continental"

    @logger_decorator
    def patch(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo para actualizar periodo_instituciones
        """
        cursor.execute(
            self.queries.select_query(
                table=self.queries.periods_oaes,
                where=[
                    self.queries.periods_oaes.periodo_id == kwargs["period_id"],
                    self.queries.periods_oaes.oae_id == kwargs["oae_id"],
                ],
            )
        )

        data = cursor.fetchone()
        if not data:
            return {"message": "periodo institucion no encontrada"}, 404
        else:
            estado = 1
            habilitado = True
            fecha_cierre = None

            if data["estado"] in [1, 2, 3, 6]:
                estado = 7
                habilitado = False
                fecha_cierre = datetime.now(pytz.timezone(self.tzone)).strftime(self.dateformat_specific)

            cursor.execute(
                self.queries.update_query(
                    table=self.queries.periods_oaes,
                    values=[
                        (self.queries.periods_oaes.estado, estado),
                        (self.queries.periods_oaes.habilitado, habilitado),
                        (self.queries.periods_oaes.fecha_cierre, fecha_cierre),
                    ],
                    where=[
                        self.queries.periods_oaes.periodo_id == kwargs["period_id"],
                        self.queries.periods_oaes.oae_id == kwargs["oae_id"],
                    ],
                )
            )

        return {"message": "periodo institución actualizado"}, 200
