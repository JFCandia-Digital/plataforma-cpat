import os
from flask_caching import Cache


cache = Cache(config={
    'CACHE_TYPE': 'RedisCache',
    'CACHE_REDIS_URL': os.environ.get('REDIS_URL_2', 'redis://localhost:6379'),
    'CACHE_DEFAULT_TIMEOUT': 3600,
})
