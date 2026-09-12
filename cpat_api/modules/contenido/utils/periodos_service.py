import logging, os, requests, json
from urllib3.exceptions import ConnectTimeoutError
from cpat_api.modules.contenido.models.resources import PreguntasHabilitadas
from marshmallow.exceptions import ValidationError

logger = logging.getLogger(__name__)

TIMEOUT = float(os.getenv("PERIODOS_TIMEOUT") or 5)
PERIODOS_SRV_URL=os.getenv('PERIODOS_SRV_URL','https://administracion/estado-periodo')

# HTTPS connection configuration
verify_https_config = False


class PeriodosException(Exception):
    pass 

def fetch_preguntas_habilitadas(oae_id: int) -> dict:
    logger.info("Ingresando a fetch_preguntas_habilitadas")

    logger.debug(f"El oae_id es: {oae_id}")
    logger.debug(f"El url es: {PERIODOS_SRV_URL}")
    data = {}

    default_response = PreguntasHabilitadas().load( {
            "periodo_id": 0, "periodo_abierto": False, "preguntas_habilitadas" : []
        } )
    
    try:
        querystring = {
            "oae_id": oae_id,
            "modulo": "caracterizacion" 
        }
        
        response = requests.get(
            PERIODOS_SRV_URL,
            params=querystring,
            timeout=TIMEOUT,
            verify=verify_https_config
        )

        logger.info("El response fue: {}".format(json.loads(response.content)))
        logger.info(f"El status_code: {response.status_code}")

        if response.status_code == 200 and 'preguntas_habilitadas' in json.loads(response.content):
            data = json.loads(response.content)
            logger.debug(f"data {data}")
            p = PreguntasHabilitadas().load(data)
            logger.debug(p)
            return data
        elif response.status_code != 200:
            logger.warning('No se encontró el periodo. Retornando default')
            logger.warning(response.status_code)
            return default_response
        else:
            logger.warning(f'Retornando default: {default_response}')
            return default_response
        
    except ConnectTimeoutError:
        logger.error(f"Se ha excedido el tiempo de espera")
        return default_response

    except ValidationError:
        # No hay estructura valida, entonces va una vacia por defecto.
        logger.exception("Respuesta invalida")
        return default_response
    
    except Exception as e:
        logger.exception(f'Error en fetch_preguntas_habilitadas: {e}')
        return default_response
