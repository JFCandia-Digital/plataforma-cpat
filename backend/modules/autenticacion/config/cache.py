import os
from flask_caching import Cache

from backend.shared.redis_client import get_redis_url


cache = Cache(
    config={
        "CACHE_TYPE": "RedisCache",
        "CACHE_REDIS_URL": get_redis_url() or os.environ.get("REDIS_URL"),
        "CACHE_DEFAULT_TIMEOUT": 3600,
    }
)
