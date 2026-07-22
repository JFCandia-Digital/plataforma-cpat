import os
import pytz
import logging
import requests
import pandas as pd
from config import cache
from config.db import db
from dto import OaeSchema
from sqlalchemy import text
from datetime import datetime
from flask.views import MethodView
from sqlalchemy.exc import SQLAlchemyError
from flask_smorest import Blueprint, abort
from check_permission import check_permission
from helpers.utils import (
    send_notification, 
    get_lawid_by_oae, 
    notification_by_stage_type, 
    get_user_full_name, 
    f_period_state, 
    f_period_state_update,
    execute_stage_action,
    current_time
)
from models import OaeModel, OaeSubgroupModel, GeneratedFileModel
from helpers.file_manager_s3 import FileManagerS3
from flask import jsonify, request, make_response, send_file
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum
from sqlalchemy import desc

blp = Blueprint("OAE", __name__, description="Intituciones")


@blp.route("/entity/codificador")
class CodificadorCollection(MethodView):
    @check_permission(ResourceEnum.OAE_FOLLOW_UP, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    def get(self):
        """ List oae Codificador """
        oaes = OaeModel.query.all()
        data = cache.get("dataCodificador")
        if data is None:
            r = requests.get(os.getenv('CODIFICADOR_URL'))
            data = r.json()
            cache.set('dataCodificador', data, 86400)
        oaes_dict = {oae["codigo"]: oae for oae in data['codigos']}
        for id_dict in [{"id": project.id, "codigo": project.codigo} for project in oaes]:
            codigo = id_dict["codigo"]
            id_valor = id_dict["id"]
            if codigo in oaes_dict:
                oaes_dict[codigo]["id_interno"] = id_valor
        return list(oaes_dict.values()), 200


@blp.route("/entity/oae/subgroup")
class OaeCollection(MethodView):
    @check_permission(ResourceEnum.OAE_FOLLOW_UP, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, OaeSchema(many=True))
    def get(self):
        groups = request.args.getlist('group')
        query = OaeModel.query
        if groups:
            query = query.filter(OaeModel.grupo_institucion.in_(groups))
        #return jsonify([{col.name: getattr(oae, col.name) for col in oae.__table__.columns} for oae in query.all()])
        return jsonify([{'id': oae.id, 'codigo': oae.codigo, 'descripcion': oae.descripcion} for oae in query.all()])


@blp.route("/entity/oae")
class OaeCollection(MethodView):
    @check_permission(ResourceEnum.OAE_FOLLOW_UP, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, OaeSchema(many=True))
    def get(self):
        """ List OAE """
        groups = request.args.getlist('group')
        query = OaeModel.query
        if groups:
            query = query.filter(OaeModel.grupo_institucion.in_(groups))
        return query.all()


    @check_permission(ResourceEnum.OAE_FOLLOW_UP, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.CREATE}', request)
    @blp.arguments(OaeSchema)
    @blp.response(200)
    def post(self, args):
        """ Create Oae """
        oae = OaeModel(**args)
        db.session.add(oae)
        db.session.commit()
        return jsonify(oae.id)


@blp.route("/entity/oae/list")
class OaeCollection(MethodView):
    @check_permission(ResourceEnum.FORM, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, OaeSchema(many=True))
    def get(self):
        try:
            user   = request.headers.get('x-rol-name')
            oae_id = request.headers.get('x-oae-id')

            if user in ['invitado_general', 'super_admin', 'admin_agenda']:
                oae_ids = (
                    db.session.query(OaeSubgroupModel.oae_id)
                    .distinct()
                    .all()
                )
                oae_ids = [id for (id,) in oae_ids]
                if oae_ids:
                    oaes = db.session.query(OaeModel).filter(OaeModel.id.in_(oae_ids)).all()
                    return jsonify([oae.to_dict() for oae in oaes])
                else:
                    return jsonify({"message": "No OAEs are currently associated with any subgroups."}), 404

            elif user == 'invitado_ministerial':
                oae = db.session.query(OaeModel).filter_by(id=oae_id).first()
                if not oae.info_extra:
                    return jsonify({"message": f"The role '{user}' has no info_extra in this OAE."}), 404
                id_ministerio = oae.codigo_oae
                if not id_ministerio:
                    return jsonify({"message": "id_ministerio not found in info_extra"}), 404
                oaes = db.session.query(OaeModel).filter(
                    OaeModel.info_extra['id_ministerio'].astext == str(id_ministerio)
                ).all()
                if oaes: return jsonify([oae.to_dict() for oae in oaes])
                else: return jsonify({"message": f"The id_ministerio '{id_ministerio}' for role '{user}' has no associated OAEs."}), 404
        except Exception as e:
            logging.error(f"Error in get OAEs/list: {e}")
            return jsonify({"error": f"Internal Server Error"}), 500


@blp.route("/entity/oae/<string:item_id>")
class Item(MethodView):
    @check_permission(ResourceEnum.OAE_FOLLOW_UP, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ONE}', request)
    @blp.response(200, OaeSchema)
    def get(self, item_id):
        item = OaeModel.query.get_or_404(item_id)
        return item

    @check_permission(ResourceEnum.OAE_FOLLOW_UP, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.UPDATE}', request)
    @blp.arguments(OaeSchema)
    @blp.response(200, OaeSchema)
    def put(self, item_data, item_id):
        try:
            item = OaeModel.query.get_or_404(item_id)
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
                return jsonify({"message": "Item not update."}), 400
            db.session.commit()
            return item
        except SQLAlchemyError:
            abort(500, message="An error occurred while inserting the item.")

    @check_permission(ResourceEnum.OAE_FOLLOW_UP, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.DELETE}', request)
    def delete(self, item_id):
        item = OaeModel.query.get_or_404(item_id)
        item.delete()
        db.session.commit()
        return jsonify({"message": "Item deleted."}), 200


@blp.route("/entity/oae/search")
class OaeCollection(MethodView):
    @check_permission(ResourceEnum.OAE_FOLLOW_UP, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, OaeSchema(many=True))
    def get(self):
        """ Search OAE by Name (description) """
        search_query = request.args.get('q')  # Obtiene el parámetro 'q' de la URL
        if not search_query:
            return jsonify({'message': 'Especifica un término de búsqueda'}), 400
        institutions = OaeModel.query.filter(OaeModel.descripcion.ilike(f'%{search_query}%')).all()
        return institutions


@blp.route("/entity/oae/download-file")
class OaeReport(MethodView):
    @check_permission(ResourceEnum.OAE_FOLLOW_UP, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.REPORT_DOWNLOAD}', request)
    def get(self):
        """ Downloads all institutions in XLSX format """
        oae_data = OaeModel.query.all()
        df = pd.DataFrame([oae.to_dict_report() for oae in oae_data])
        excel_file = 'instituciones_data.xlsx'
        df.to_excel(excel_file, index=False)
        response = make_response(send_file(excel_file, as_attachment=True))
        response.headers['Content-Disposition'] = 'attachment; filename=instituciones_data.xlsx'
        response.headers['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        try:
            return response
        finally:
            os.remove(excel_file)


@blp.route("/entity/oae/state/period/<string:oae_id>")
class OaeStatePeriod(MethodView):
    @check_permission(ResourceEnum.QUESTION, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, OaeSchema(many=True))
    def get(self, oae_id):
        try:
            res = f_period_state(oae_id, request.headers.get('x-rol-name'))
            '''if res.get("implement").get("updated_by"): 
                res["implement"]["updated_by"] = get_user_full_name(res["implement"]["updated_by"])'''
            return jsonify(res),200
        except Exception as e:
            return jsonify({"error": f"Internal Server Error"}), 500
        

@blp.route("/entity/oae/download-comprobante/<string:oae_id>/<string:stage>")
class OaePresignedURL(MethodView):
    @check_permission(ResourceEnum.QUESTION, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    def get(self, oae_id, stage):
        try:     
            path_otf = db.session.query(GeneratedFileModel.name).filter_by(
                oae_id=oae_id, 
                stage=stage
            ).order_by(
                desc(GeneratedFileModel.created_at)
            ).limit(1).scalar()

            filemanager = FileManagerS3()
            if not filemanager.file_exists(path_otf):
                return jsonify({'message': f"No se encontró el comprobante."}), 404
            else:
                success, url = filemanager.presigned_file_url(path_otf)
                if success:
                    return jsonify({"download_url": url}), 200
                else:
                    return jsonify({"message": "Error al obtener comprobante.", "download_url": None}), 500
        except Exception as e:
            logging.error(f"Error al obtener Comprobante: {str(e)}")
            return jsonify({"error": f"Internal Server Error"}), 500



@blp.route("/entity/oae/state/send/<string:oae_id>")
class OaeStatePeriod(MethodView):
    #@check_permission(ResourceEnum.QUESTION, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.UPDATE}', request)
    def put(self, oae_id):
        try:
            now          = current_time()
            rolename     = request.headers.get('x-rol-name')
            period_state = f_period_state(oae_id, rolename)
            period_id    = period_state.get("period_id")

            if rolename!= 'admin_institucional':
                return jsonify({"message": "Perfil no habilitado para enviar"}), 400
            
            res = f_period_state_update(period_id, oae_id, now)
            
            if(res.get("code") != 200):
                return jsonify({"message": res.get("msg")}), 422
                
            period_state2 = f_period_state(oae_id, rolename)

            if execute_stage_action(oae_id, period_id, res.get("data"), period_state2, now): 
                return jsonify({"message": "Etapas cerradas correctamente."}), 200
            else: 
                return jsonify({"error": "Internal Server Error"}), 500
        except Exception as e:
            logging.error(f"Error: {str(e)}")
            return jsonify({"error": "Internal Server Error"}), 500

