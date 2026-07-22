from flask import jsonify, request
from flask.views import MethodView
from flask_smorest import Blueprint, abort
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import joinedload
from check_permission import check_permission
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum
from config import cache
from config.db import db
from dto import SubgroupSchema, OaeSubgroupSchema
from models import (
    SubgroupModel,
    OaeSubgroupModel,
    OaeModel,
    FormSubgroupModel
)
import logging
from helpers.utils import unbound
from uuid import UUID
from sqlalchemy import not_


blp = Blueprint("Subgroup", __name__, description="Subgroup")

@blp.route("/entity/subgroup")
class SubgroupCollection(MethodView):
    @check_permission(ResourceEnum.OAE_GROUP, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.CREATE}', request)
    @blp.arguments(SubgroupSchema)
    @blp.response(201)
    def post(self, args):
        try:
            oae_subgroups_data = args.pop("oae_subgroup", [])
            new_subgroup = SubgroupModel(**args)
            db.session.add(new_subgroup)
            db.session.commit()
            if oae_subgroups_data:
                oae_subgroups = [
                    OaeSubgroupModel(oae_id=subgroup["id_oae"], subgroup_id=new_subgroup.id)
                    for subgroup in oae_subgroups_data
                ]
                db.session.add_all(oae_subgroups)
                db.session.commit()
            return jsonify({"id": new_subgroup.id}), 201
        except SQLAlchemyError as e:
            abort(500, message="An error occurred while inserting the data.")



@blp.route("/entity/subgroup/oae/<string:subgroup_id>")
class SubgroupCollection(MethodView):
    @check_permission(ResourceEnum.OAE_GROUP, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, SubgroupSchema(many=True))
    def get(self, subgroup_id):
        try:
            subgroup = (
                db.session.query(SubgroupModel)
                .options(joinedload(SubgroupModel.oae_subgroup).joinedload(OaeSubgroupModel.oae))
                .filter(SubgroupModel.id == subgroup_id)
                .first()
            )
            if not subgroup:
                return jsonify({"error": "Subgrupo no encontrado"}), 404

            assigned_oaes = [
                {
                    "id_oae": oae_subgroup.oae_id,
                    "descripcion": oae_subgroup.oae.descripcion,
                    "codigo": oae_subgroup.oae.codigo,
                }
                for oae_subgroup in subgroup.oae_subgroup
            ]
            assigned_ids = [oae["id_oae"] for oae in assigned_oaes]
            unassigned_oaes = (
                db.session.query(OaeModel)
                .filter(not_(OaeModel.id.in_(assigned_ids)))
                .all()
            )
            unassigned_result = [
                {
                    "id_oae": oae.id,
                    "descripcion": oae.descripcion,
                    "codigo": oae.codigo,
                }
                for oae in unassigned_oaes
            ]
            result = SubgroupSchema().dump(subgroup)
            result["oae_subgroup"] = assigned_oaes
            result["oae_unassigned"] = unassigned_result
            return jsonify(result), 200
        except SQLAlchemyError as e:
            db.session.rollback()
            return {"error": "Error al obtener los datos del subgrupo"}, 500



    @check_permission(ResourceEnum.OAE_GROUP, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.UPDATE}', request)
    @blp.response(200, SubgroupSchema)
    def put(self, subgroup_id):
        try:
            args = request.get_json()
            subgroup_instance = SubgroupModel.query.get_or_404(subgroup_id)
            subgroup_instance.name  = args.get("name", subgroup_instance.name)
            subgroup_instance.active = args.get("active", subgroup_instance.active)
            subgroup_instance.law_id = args.get("law_id", subgroup_instance.law_id)
            subgroup_instance.description = args.get("description", subgroup_instance.description)
            if "oae_subgroup" in args:
                new_oae_ids = {str(subgroup["id_oae"]).strip() for subgroup in args.get("oae_subgroup", []) if
                               "id_oae" in subgroup}
                existing_oae_ids = {str(oae_subgroup.oae_id).strip() for oae_subgroup in subgroup_instance.oae_subgroup}

                to_delete = existing_oae_ids - new_oae_ids
                to_delete_uuids = [UUID(oae_id) for oae_id in to_delete]
                if to_delete_uuids:
                    OaeSubgroupModel.query.filter(
                        OaeSubgroupModel.subgroup_id == subgroup_id,
                        OaeSubgroupModel.oae_id.in_(to_delete_uuids)
                    ).delete()

                to_insert = new_oae_ids - existing_oae_ids
                if to_insert:
                    new_oae_subgroups = [
                        OaeSubgroupModel(oae_id=oae_id, subgroup_id=subgroup_id)
                        for oae_id in to_insert
                    ]
                    db.session.add_all(new_oae_subgroups)
            db.session.commit()
            return jsonify({"id": subgroup_instance.id, "message": "Record successfully updated!"}), 200
        except SQLAlchemyError as e:
            print (e)
            abort(500, message="An error occurred while updating the data.")



    @check_permission(ResourceEnum.OAE_GROUP, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.DELETE}', request)
    def delete(self, subgroup_id):
        try:
            subgroup_instance = SubgroupModel.query.get_or_404(subgroup_id)
            unbound(OaeSubgroupModel, subgroup_instance, "subgroup_id")
            unbound(FormSubgroupModel, subgroup_instance, "subgroup_id")
            subgroup_instance.delete()
            db.session.commit()
            return jsonify({"message": "Record and associated data successfully deleted!"}), 200
        except SQLAlchemyError:
            abort(500, message="An error occurred while deleting the data.")


@blp.route("/entity/subgroup/oae/law/<string:law_id>")
class SubgroupCollection(MethodView):
    @check_permission(ResourceEnum.OAE_GROUP, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, SubgroupSchema(many=True))
    def get(self, law_id):
        try:
            subgroups = (
                db.session.query(SubgroupModel)
                .options(joinedload(SubgroupModel.oae_subgroup))
                .filter(SubgroupModel.law_id == law_id)
                .all()
            )
            if not subgroups:
                return jsonify({"message": "No subgroups found"}), 404
            result = SubgroupSchema(many=True).dump(subgroups)
            for subgroup_data, subgroup in zip(result, subgroups):
                subgroup_data["oae_subgroup"] = [
                    {"id_oae": oae_subgroup.oae_id, "descripcion": oae_subgroup.oae.descripcion}
                    for oae_subgroup in subgroup.oae_subgroup
                ] or []
            return jsonify({"subgroups": result}), 200
        except SQLAlchemyError as e:
            abort(500, message="An error occurred while getting the data.")



@blp.route("/entity/subgroup/<string:law_id>")
class SubgroupCollection(MethodView):
    @check_permission(ResourceEnum.OAE_GROUP, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, SubgroupSchema(many=True))
    def get(self, law_id):
        logging.info(f'get Subgroup ID: {law_id}')
        oae_groups = SubgroupModel.query.filter(SubgroupModel.law_id==law_id).all()
        return oae_groups