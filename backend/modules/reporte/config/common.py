import os
from decouple import config
from pathlib import Path


class BaseConfig:
    """
    Base class for application configuration.
    """
    BASE_PATH = Path(__file__).parent.parent
    TMP_DIR   = f'{BASE_PATH}/'
    REPORTS_TEMPLATE_DIR = f'{BASE_PATH}/service/templates'
    #APIDOCS_PATH = f'{BASE_PATH}/apidef/apidef-swagger.yaml'
    S3_REPORTS_BUCKET = os.getenv('S3_REPORTS_BUCKET')
    PERIODS_SRV_URL = os.getenv('PERIODS_SRV_URL')
    ALLOWED_HOSTS = str(config('ALLOWED_HOSTS', default='*')).split(',')
    TIME_ZONE = os.getenv('TIME_ZONE')

