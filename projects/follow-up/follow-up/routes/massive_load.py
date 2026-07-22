from flask import jsonify, request
from flask.views import MethodView
from flask_smorest import Blueprint, abort
from sqlalchemy.exc import SQLAlchemyError
from check_permission import check_permission
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum
from config import cache
from config.db import db
from dto import OaeSchema
from models import OaeModel
import json
import requests
import os
import logging

logging.basicConfig(format='%(asctime)s | %(levelname)s: %(message)s', level=logging.INFO)

blp = Blueprint("MassiveLoad", __name__, description="Massive load of users")

def str_to_dict(string_value: str) -> dict:
    return json.loads(string_value)


@blp.route("/massive-load")
class MassiveLoadCollection(MethodView):
    @check_permission(ResourceEnum.MASSIVE_LOAD, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.CREATE}', request)
    def post(self):
        cached_oae_data = cache.get("dataCodificador")
        if cached_oae_data is None:
            r = requests.get(os.getenv('CODIFICADOR_URL'))
            cached_oae_data = r.json()
            cache.set('dataCodificador', cached_oae_data, 86400)
        oaes_dict = {oae["codigo"]: oae for oae in cached_oae_data['codigos']}
        for row in list(oaes_dict.values()):
            info_extra = str_to_dict(row["info_extra"])
            oae_instance = OaeModel(
                codigo=row["codigo"],
                grupo_institucion=info_extra["grupo_ltd"] if ("grupo_ltd" in info_extra and info_extra.get("grupo_ltd")!="") else None,
                descripcion=row["descripcion"],
                codigo_oae=row["secuencia"],
                fecha_cambio=row["fecha_cambio"],
                fecha_fin=row["fecha_fin"],
                fecha_inicio=row["fecha_inicio"],
                id_codificacion=row["IdCodificacion"],
                info_extra=info_extra,
                padre=row["padre"],
                id_codigo_padre_jerarquico=row[
                    "id_codigo_padre_jerarquico"],
                secuencia=row["secuencia"],
                identificador=row["identificador"],
                vigente=row["vigente"]
            )
            db.session.add(oae_instance)
            db.session.flush()
            logging.info(f"Institucion {row['descripcion']} añadido")
        db.session.commit()
        return {"message": "Massive load completed."}, 200
