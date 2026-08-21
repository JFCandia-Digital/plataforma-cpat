from flask_sqlalchemy import SQLAlchemy
from flask_marshmallow import Marshmallow
import redis
from rq import Queue
import os

db = SQLAlchemy()
ma = Marshmallow()

redis_url = f"redis://{os.getenv('REDIS_HOST', 'cpat-redis')}:{os.getenv('REDIS_PORT', 6379)}"
conn = redis.from_url(redis_url)
queue = Queue(os.getenv('QUEUE_NAME', 'reportes'),connection=conn)
