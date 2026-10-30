'''import logging, yaml, os, logging.config

LOG_CONFIG=os.getenv('LOG_CONFIG')
with open(LOG_CONFIG, 'r') as stream:
    config = yaml.load(stream, Loader=yaml.FullLoader)
logging.config.dictConfig(config)
logger = logging.getLogger(__name__)
logger.info('Incializando logger')
logger.info(__name__)'''
