from flask_sqlalchemy import SQLAlchemy
from flask_marshmallow import Marshmallow
from rq import Queue
import os

from backend.shared.redis_client import get_redis

ma = Marshmallow()

conn = get_redis(decode_responses=False)
queue = Queue(os.getenv("QUEUE_NAME", "reportes"), connection=conn)
