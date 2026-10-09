import json
import multiprocessing
import os

host = os.getenv("HOST", "0.0.0.0")
port = os.getenv("PORT", "8000")
bind = os.getenv("BIND") or f"{host}:{port}"
workers = int(os.getenv("WEB_CONCURRENCY", "2"))
loglevel = os.getenv("LOG_LEVEL", "INFO")
errorlog = "-"
accesslog = "-"
keepalive = 120
timeout = int(os.getenv("GUNICORN_TIMEOUT", "120"))
print(json.dumps({"bind": bind, "workers": workers, "timeout": timeout}))
_ = multiprocessing


def post_fork(server, worker):
    try:
        from backend.shared.db_connector.connector import reset_pools
        reset_pools()
    except Exception:
        pass
