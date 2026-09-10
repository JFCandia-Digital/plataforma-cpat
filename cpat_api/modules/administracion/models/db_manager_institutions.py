from datetime import datetime
import requests

from cpat_api.modules.administracion.models.base_db_manager import BaseDBMaganer
from cpat_api.modules.administracion.utils.logger import logger_decorator
from cpat_api.modules.administracion.utils.responses_factory import ResponseFactory
from cpat_api.modules.administracion.utils.queries import Queries
import json
import pandas as pd
import io


class DBInstitutionsManager(BaseDBMaganer):
    def __init__(self):
        self.queries = Queries()

    # @logger_decorator
    def get(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo para listar las instituciones en la BD
        """
        cursor.execute(self.queries.get_insituciones(oae_id=kwargs.get('oae_id'), ministerio=kwargs['query_string_params'].get('ministerio')))
        response = cursor.fetchall()
        if kwargs.get('oae_id') and not response:
            return ResponseFactory.not_found(key='oae_id', message=f'No existe la institucion con el id {kwargs["oae_id"]}.')
        return response[0] if kwargs.get('oae_id') else {'Items': response}, 200

    @logger_decorator
    def post(self, cursor: object, **kwargs) -> tuple:
        """
        Metodo para actualizar las instituciones en la BD
        """
        cursor.execute(self.queries.update_query(table=self.queries.oaes,
                                                 values=[(self.queries.oaes.vigente, False),
                                                         (self.queries.oaes.oae_principal, None)]))
        institutions = self._get_institutions_from_api()
        errors = {}
        updated_date = str(datetime.today())
        total_errores = 0
        for oae in institutions:
            info_extra = json.loads(oae['info_extra'])
            if info_extra["oae_principal"] in ["1", 1]:
                total_errores += 1
                oae['updated_date'] = updated_date
                try:
                    query = self.queries.upsert_oaes_query(oae)
                    cursor.execute(query)
                except Exception as e:
                    errors[oae['id']] = ['No se actualizo correctamente la oae en la base de datos.']

        status = 200
        if len(errors) == total_errores:
            status = 500
            response = {"mensaje": "Error en la ejecución"}
        if errors:
            status = 207
            response = {"mensaje": "Ejecución completada con errores"}
        else:
            response = {"mensaje": "Ejecución correcta"}
        return response, status


    @logger_decorator
    def put(self, cursor: object, **kwargs) -> tuple:
        cursor.execute(self.queries.get_insituciones(oae_id=kwargs['oae_id'], ministerio=None))
        response = cursor.fetchall()
        if kwargs.get('oae_id') and not response:
            return ResponseFactory.not_found(key='oae_id', message=f'No existe la institucion con el id {kwargs["oae_id"]}.')
        cursor.execute(self.queries.update_query(
            table=self.queries.oaes,
            values=[(self.queries.oaes.descripcion, kwargs['body']['descripcion']), 
                (self.queries.oaes.indicador_transformacion_digital, kwargs['body']['indicador_transformacion_digital'])],
            where=[self.queries.oaes.id==kwargs['oae_id']],
            returning=True
        ))
        return cursor.fetchone(), 200
    
    def _get_institutions_from_api(self):
        response = requests.get('https://api.codificador.digital.gob.cl/codigos/1')
        return response.json()['codigos']

    def _institutions_excel(self, data):
        df = pd.DataFrame(data)
        output = io.BytesIO()
        #nombre_hoja = f'Instituciones_{datetime.now().strftime("%Y%m%d")}'
        nombre_hoja = f'Instituciones'

        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name=nombre_hoja, index=False, header=True)

        output.seek(0)
        return output
