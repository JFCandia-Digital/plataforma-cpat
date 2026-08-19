import logging, yaml, os, logging.config
from pathlib import Path

# 1. Leer la variable del entorno
log_config_env = os.getenv('LOG_CONFIG', '')

# 2. SI NO EMPIEZA CON '/', SE LA AGREGAMOS A LA FUERZA
if log_config_env and not log_config_env.startswith('/'):
    log_config_env = '/' + log_config_env

# 3. Convertir a un objeto Path absoluto corregido
LOG_CONFIG = Path(log_config_env).resolve()

with open(LOG_CONFIG, 'r') as stream:
    config = yaml.load(stream, Loader=yaml.FullLoader)
logging.config.dictConfig(config)
logger = logging.getLogger(__name__)
logger.info('Inicializando logger')
logger.info(__name__)