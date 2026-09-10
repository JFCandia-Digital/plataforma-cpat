from abc import abstractclassmethod
import io
import logging
import os
import pandas as pd
import zipfile

from cpat_api.modules.administracion.utils.s3_actions import read_s3_object


class ExcelManager:
    bucket_name = os.getenv('S3_UPLOAD_BUCKET')

    def __init__(self, prefix: str, file_name:str) -> None:
        logging.info(f'Nombre del archivo: {file_name}')
        self.excel_data = read_s3_object(bucket_name=self.bucket_name, prefix=prefix, file_name=file_name)

    def excel_processor(self, **kwargs):
        try:
            self.df = pd.read_excel(io.BytesIO(self.excel_data), engine='openpyxl')
        except zipfile.BadZipFile:
            logging.info('El archivo no tiene formato xlsx.')
            return {'archivo': ['El archivo no tiene formato xlsx']}, 415
        else:
            logging.info('Se carga el dataframe con los datos del excel.')
            return self._validate_df(**kwargs)
    
    @abstractclassmethod
    def _validate_df(self, **kwargs) -> tuple:
        pass