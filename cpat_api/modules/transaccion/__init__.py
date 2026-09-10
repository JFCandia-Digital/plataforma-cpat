import logging, yaml, os, logging.config
from pathlib import Path

_default_log = Path(__file__).resolve().parent / "config" / "log_config.yaml"
log_config_env = os.getenv("LOG_CONFIG", "")
if not log_config_env:
    log_config_env = str(_default_log)
elif not log_config_env.startswith("/"):
    log_config_env = "/" + log_config_env

LOG_CONFIG = Path(log_config_env).resolve()

with open(LOG_CONFIG, 'r') as stream:
    config = yaml.load(stream, Loader=yaml.FullLoader)
logging.config.dictConfig(config)
logger = logging.getLogger(__name__)
logger.info('Inicializando logger')
logger.info(__name__)