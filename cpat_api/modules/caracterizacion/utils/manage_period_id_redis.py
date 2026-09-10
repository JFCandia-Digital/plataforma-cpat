from cpat_api.modules.caracterizacion.utils.db import Cache
import os, logging

logger = logging.getLogger(__name__)

# set a ttl of 1 day in miliseconds
ttl_period_id = os.getenv('TTL_MLS_PERIOD_ID', 86400000)
cache = Cache(
    os.getenv('REDIS_HOST'),
    os.getenv('REDIS_PORT'),
    ttl=ttl_period_id,
    bd=11
)

def save_period_id_redis(period_id):
    '''
    Used to store the period_id in redis.

    Values like period ID don't change frequently, so we can store them in redis.
    '''
    logger.info(f'Storing period_id in redis: {period_id}')

    cache_key = 'audit_period_id'
    cache.set(cache_key, period_id)


def get_period_id_redis():
    '''
    Used to get the period_id from redis.
    '''
    try:
        cache_key = 'audit_period_id'
        value = cache.get(cache_key)
        logging.info(f'Retriving period_id in redis {value}')
        return value
    except Exception as e:
        logging.error(f'Error al obtener period_id desde redis: {e}')
        return None


