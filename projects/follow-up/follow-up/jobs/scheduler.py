import os
from flask_apscheduler import APScheduler

class SchedulerConfig:
    SCHEDULER_JOBSTORES = {
        "default": {
            "type": "sqlalchemy",
            "url": os.getenv("DATABASE_URL").replace("postgresql://", "postgresql+psycopg2://")
        }
    }
    SCHEDULER_API_ENABLED = True
scheduler = APScheduler()

def init_scheduler(app):
    app.config.from_object(SchedulerConfig)
    scheduler.init_app(app)
    scheduler.start()
