import logging
from .db import db
from functools import wraps
from flask import request
from models import AuditModel

def obtener_cabecera(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        cabeceras = {}
        cabeceras["oae_id"] = request.headers.get('X-OAE-ID', None)
        #cabeceras["rol_id"] = request.headers.get('X-ROLE-ID', None)
        cabeceras["user_id"] = request.headers.get('X-USER-ID', None)
        cabeceras["ip_address"] = request.headers.get('X-IP-ADDRESS', None)
        kwargs["cabeceras"] = cabeceras
        return func(*args, **kwargs)
    return wrapper


def registrar_audit(**kwargs):
    try:
        audit_model = AuditModel(**kwargs)
        db.session.add(audit_model)
        db.session.commit()
        logging.info(f'Auditoría registrada : {audit_model.id}')
        return True
    except Exception as e:
        logging.error(f"Error al registrar auditoria - {e}")
        return False
