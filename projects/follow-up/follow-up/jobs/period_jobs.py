from config.db import db
from sqlalchemy import text
import os, requests, logging
from jobs.scheduler import scheduler
from models import PeriodModel, SubgroupModel, OaeSubgroupModel


def new_job(func,period, run_date):
    scheduler.add_job(
        id=f"{func}_{period.id}",
        func=func,
        trigger="date",
        run_date=run_date,
        args=[period.id, period.law_id],
        replace_existing=True
    )

def notify_period_created(period_id, law_id):
    try:
        app = scheduler.app
        with app.app_context():
            period = PeriodModel.query.get(period_id)
            if not period:
                return
            oae_ids = (
                db.session.query(OaeSubgroupModel.oae_id)
                .join(SubgroupModel, SubgroupModel.id == OaeSubgroupModel.subgroup_id)
                .filter(SubgroupModel.law_id == law_id)
                .distinct()
                .all()
            )
            oae_ids = [str(o[0]) for o in oae_ids]
            notification = {'notification_id': 'crear_periodo', 'law_id': str(law_id), 'oaes_ids': oae_ids,
                            'bodyParameters': {"period_name": period.name, "date_ini": str(period.start),
                                               "date_end": str(period.end), "description": period.description}}
            res = send_notification(notification)
            register_job_history(period_id, law_id, res, "notify_period_created")
    except Exception as e:
        logging.error(f"❌ Error en notify_period_created: {e}")


def send_notification(notification):
    try:
        base_url = os.getenv("USER_URL", "http://localhost:8003/user/")
        url      = f"{base_url}entity/automatic_notifications/send"
        res      = requests.post(url, json=notification)
        res.raise_for_status()
        return res.status_code
    except Exception as e:
        logging.error(f"❌ Error sending notification 'crear_periodo': {e}")
        return e

def process_period_end(period_id, law_id):
    try:
        app = scheduler.app
        with app.app_context():
            period = PeriodModel.query.get(period_id)
            if not period:
                return
            functions = ['history.f_registry_forms_history', 'history.f_registry_plans_history']
            for f in functions:
                res = execute_registry(f, period_id, law_id)
                register_job_history(period_id, law_id, res, f)
    except Exception as e:
        logging.error(f"❌ Error en notify_period_created: {e}")


def execute_registry(sql_fn, period_id, law_id):
    try:
        db.session.execute(
            text(f"SELECT {sql_fn} (:law_id,:period_id)"),
            {"law_id": str(law_id), "period_id": str(period_id)}
        )
        db.session.commit()
        return 200
    except Exception as e:
        db.session.rollback()
        logging.error(f"❌ Error executing function: {sql_fn} for Period ID: {period_id}: {e}")
        return e


def register_job_history(period_id, law_id, status, fname):
    try:
        query = text("""
            INSERT INTO history.job_history 
                (period_id, law_id, function_name, status, created_at, active, update_at) 
            VALUES 
                (:period_id, :law_id, :function_name, :status, NOW(), TRUE, NOW());
        """)
        db.session.execute(query, {
            "period_id": str(period_id),
            "law_id": str(law_id),
            "function_name": fname,
            "status": str(status)
        })
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        logging.error(f"❌ Failed to register job history: {e}")