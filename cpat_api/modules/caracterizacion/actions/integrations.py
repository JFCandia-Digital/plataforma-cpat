import logging, os, requests, json
#import ed25519
import hashlib
from urllib3.exceptions import ConnectTimeoutError
from cpat_api.modules.caracterizacion.utils.db import Cache
from typing import Optional, Dict, Any


logger = logging.getLogger(__name__)

TIMEOUT = float(os.getenv("RNT_TIMEOUT") or 20)

cache = Cache(os.getenv('REDIS_HOST'),os.getenv('REDIS_PORT'),ttl=os.getenv('CACHE_TTL',180),bd=10)

class RNTException(Exception):
    pass 

def pull_tramites_from_rnt(url: str, params: list, token) -> Optional[Dict[str, Any]]:
    logger.info('Obteniendo datos de RNT, esto puede demorar')
    try:
        codigos = ','.join(params)
        logger.debug(codigos)
        headers = { 'Authorization' : f'Bearer {token}' }

        response = requests.post(url, headers=headers ,timeout=TIMEOUT)
        logger.debug(f'Service response: {response.status_code}')
        
        if response.status_code == 200:
            return json.loads(response.content)
        else:
            logger.error(f"Respuesta del servicio RNT: {response}")
            return None
        
    except ConnectTimeoutError:
        logger.error(f"Se ha excedido el tiempo de espera ({TIMEOUT}s)")
        return None


def rnt_login(url, login, password):
    logger.info('Obteniendo token RNT')
    token = None
    try:
        querystring = { 'login': login, "password": password }
        response = requests.post(url,params = querystring , timeout=TIMEOUT, allow_redirects = True )

        if response.status_code == 200:
            token = json.loads(response.content)
            return token
        else:
            logger.warning(response.status_code)    
            return None
        
    except ConnectTimeoutError:
        logger.exception(f"Se ha excedido el tiempo de espera ({TIMEOUT}s)")
        return None
