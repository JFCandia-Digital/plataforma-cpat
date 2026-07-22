import json
import pytz
import logging
from config.db import db
from sqlalchemy import text
from datetime import datetime
from models import UserModel, OAEModel, RoleModel

def sync_oaes_to_db(session, data, now):
    try:
        upsert = session.execute(
            text("SELECT public.f_upsert_oaes_from_codificador(:data, :now, :total)"),
            {
                "data": json.dumps(data),
                "now": now,
                "total": len(data)
            }
        ).scalar()
        session.commit()
        return upsert.get('code')
    except Exception as e:
        logging.error(f"Error: {str(e)}")
        return 500


    
def get_users(user_id, rol_name):
    user = None
    try:
        result = db.session.execute(
            text("SELECT * FROM public.f_get_users(_user_id := :user_id, _rol_name := :rol_name)"),
            {"user_id": user_id, "rol_name": rol_name}
        )
        users = [dict(zip(result.keys(), row)) for row in result.fetchall()]
        db.session.close()
        for item_user in users:
            oaes = item_user.pop("oae")
            user = UserModel(**item_user)
            oae_list = []
            for item in oaes:
                role = item.pop("role")
                item["fecha_cambio"] = item["fecha_cambio"]
                item["fecha_fin"] = item["fecha_fin"]
                item["fecha_inicio"] = item["fecha_inicio"]
                item["created_at"] = None if item["created_at"] is None else datetime.fromisoformat(item["created_at"])
                item["update_at"] = None if item["update_at"] is None else datetime.fromisoformat(item["update_at"])
                item["deleted_at"] = None if item["deleted_at"] is None else datetime.fromisoformat(item["deleted_at"])
                oae = OAEModel(**item)
                roles_list = []
                for item_role in role:
                    item_role.pop("permissions")
                    item_role.pop("role_id")
                    item_role["created_at"] = None if item_role["created_at"] is None \
                        else datetime.fromisoformat(item_role["created_at"])
                    item_role["update_at"] = None if item_role["update_at"] is None \
                        else datetime.fromisoformat(item_role["update_at"])
                    item_role["deleted_at"] = None if item_role["deleted_at"] is None \
                        else datetime.fromisoformat(item_role["deleted_at"])
                    roles = RoleModel(**item_role)
                    roles_list.append(roles)
                oae.roles = roles_list
                oae_list.append(oae)
            user.oae = oae_list
        return user
    except Exception as err:
        return user


def get_oaes():
    query = db.session.execute(text("SELECT * FROM public.oae where deleted_at is null"))
    oaes  = [dict(zip(query.keys(), row)) for row in query.fetchall()]
    return oaes

def current_time():
    return datetime.now(pytz.timezone('Chile/Continental')).strftime('%Y-%m-%d %H:%M:%S')