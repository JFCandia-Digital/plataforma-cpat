import json
import logging
import os, pytz
import requests
from config import cache
from config.db import db
from dto import OAESchema
from sqlalchemy import text
from datetime import datetime
from sqlalchemy.orm import noload
from sqlalchemy.orm import Session
from flask import request, jsonify
from flask.views import MethodView
from helpers.utils import sync_oaes_to_db, get_oaes, current_time
from models import OAEModel, OAEDb2Model
from flask_smorest import Blueprint, abort
from sqlalchemy.exc import SQLAlchemyError
from check_permission import check_permission
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum


blp = Blueprint("OAE", __name__, description="Intituciones")


@blp.route("/entity/codificador")
class CodificadorCollection(MethodView):
    @check_permission(ResourceEnum.OAE_USER, f'{ServiceEnum.USER}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, OAESchema(many=True))
    def get(self):
        return OAEModel.query.all()

    @check_permission(ResourceEnum.OAE_USER, f'{ServiceEnum.USER}-{PermissionEnum.UPDATE}', request)
    def put(self):
        try:
            response = requests.get(os.getenv('CODIFICADOR_URL'))
            upsert   = [];
            if response.status_code == 200:
                data = response.json()                
                for oae in data['codigos']:
                    info_extra = json.loads(oae.get('info_extra'))
                    if info_extra['oae_principal'] in [1, "1"]:
                        upsert.append(oae)
                #total_records = data["metadata"]["resumen"].get("total_registros", 0)
                db_follow = Session(bind=db.get_engine('db2'))
                for name, session in [("authorizer", db.session),("follow-up", db_follow)]:
                    code = sync_oaes_to_db(session, upsert, current_time())
                    if code == 500: 
                        return jsonify({"Error en el proceso de sincronización de las OAEs."}), code
                return jsonify(get_oaes()), 200
            else:
                return jsonify({"No se encontraron OAEs"}), 404
        except Exception as e:
            logging.error(f"{e}")
            return jsonify({"Error en el proceso de sincronización de las OAEs."}), 500


@blp.route("/entity/oae")
class OaeCollection(MethodView):
    @check_permission(ResourceEnum.OAE_USER, f'{ServiceEnum.USER}-{PermissionEnum.READ_ALL}', request)
    def get(self):
        return jsonify(get_oaes()), 200


    @check_permission(ResourceEnum.OAE_USER, f'{ServiceEnum.USER}-{PermissionEnum.CREATE}', request)
    @blp.arguments(OAESchema)
    @blp.response(200)
    def post(self, args):
        """ Create Oae """
        oae = OAEModel(**args)
        db.session.add(oae)
        db.session.commit()
        return jsonify(oae.id)


@blp.route("/entity/oae/<string:item_id>")
class Item(MethodView):
    @check_permission(ResourceEnum.OAE_USER, f'{ServiceEnum.USER}-{PermissionEnum.READ_ONE}', request)
    @blp.response(200, OAESchema)
    def get(self, item_id):
        item = OAEModel.query.get_or_404(item_id)
        return item

    """
    @check_permission(ResourceEnum.OAE_USER, f'{ServiceEnum.USER}-{PermissionEnum.UPDATE}', request)
    @blp.arguments(OAESchema)
    @blp.response(200, OAESchema)
    def put(self, item_data, item_id):
        try:
            item = OAEModel.query.get_or_404(item_id)
            if item:
                item.codigo = item_data["codigo"],
                item.grupo_institucion = item_data.get(
                    "grupo_institucion",
                    item_data.get("info_extra").get("clasificacion_seguimiento", "")
                ),
                item.descripcion = item_data["descripcion"],
                item.codigo_oae = item_data["codigo_oae"],
                item.fecha_cambio = item_data["fecha_cambio"],
                item.fecha_fin = item_data["fecha_fin"],
                item.fecha_inicio = item_data["fecha_inicio"],
                item.id_codificacion = item_data["id_codificacion"],
                item.info_extra = item_data.get("info_extra")
                item.padre = item_data["padre"],
                item.id_codigo_padre_jerarquico = item_data["id_codigo_padre_jerarquico"],
                item.secuencia = item_data["secuencia"],
                item.identificador = item_data["identificador"],
                item.vigente = item_data["vigente"]
            else:
                return {"message": "Item not update."}
            db.session.commit()
            return item
        except SQLAlchemyError as e:
            abort(500, message="An error occurred while inserting the item.")
    """


    @check_permission(ResourceEnum.OAE_USER, f'{ServiceEnum.USER}-{PermissionEnum.DELETE}', request)
    def delete(self, item_id):
        item = OAEModel.query.get_or_404(item_id)
        item.delete()
        db.session.commit()
        return {"message": "Item deleted."}
