import logging.config
from datetime import datetime
import pytz
from pathlib import Path
import yaml


def _chile_formatTime(self, record, datefmt=None):
    dt = datetime.fromtimestamp(record.created, pytz.timezone("America/Santiago"))
    if datefmt:
        return dt.strftime(datefmt)
    return dt.isoformat()


logging.Formatter.formatTime = _chile_formatTime

current_dir = Path(__file__).resolve().parent
yaml_path = current_dir / "log_config.yaml"

# LOG_CONFIG=os.getenv('LOG_CONFIG')
with open(yaml_path, "r") as stream:
    config = yaml.load(stream, Loader=yaml.FullLoader)
logging.config.dictConfig(config)
logger = logging.getLogger(__name__)
logger.info("Incializando logger")
logger.info(__name__)
