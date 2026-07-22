import os
import json
import pytz
import logging
from config.db import db
from datetime import datetime
from flask import jsonify, request
from flask.views import MethodView
from flask_smorest import Blueprint
from sqlalchemy import text, create_engine
from check_permission import check_permission
from reports.generate_plan import DOWNLOAD_PLAN
from reports.generate_otf import OTF
from helpers.utils import f_score_subdimensions, f_prioritized_subdimensions, f_status_check, f_percentage_plan, notification_by_stage_type, update_initiative_oae, check_plan_availability, send_notification, current_time
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum
from models import (
    SubdimensionScoreOaeModel,
    InitiativeCatalogModel,
    InitiativeOaeModel,
    ActivityCatalogModel,
    ActivityMilestoneModel,
    OaeObjetiveModel
)

blp = Blueprint("PLAN", __name__, description="Plan")

@blp.route("/entity/dimensions/score/<string:oae_id>")
class PlanCollection(MethodView):
    @check_permission(ResourceEnum.PLAN, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    def get(self, oae_id):
        scores_payload = f_score_subdimensions(oae_id)
        return scores_payload


@blp.route("/entity/dimensions/prioritized/<string:oae_id>")
class PlanCollection(MethodView):
    @check_permission(ResourceEnum.PLAN, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.UPDATE}', request)
    def put(self, oae_id):
        try:
            if plan_disabled := check_plan_availability(oae_id):
                return plan_disabled
            data = request.get_json()
            if not data:
                return jsonify({"error": "No data provided"}), 400

            db.session.execute(
                text("SELECT plan.f_apply_prioritization(:oae_id, :data)"),
                {"oae_id": oae_id,"data": json.dumps(data)}
            )
            db.session.commit()
            scores_payload = f_score_subdimensions(oae_id)
            return scores_payload
        except Exception as e:
            logging.error(f"Error executing function: f_apply_prioritization: {str(e)}")
            return jsonify({"error": f"Internal Server Error"}), 500



@blp.route("/entity/dimensions/defined/<string:oae_id>")
class PlanCollection(MethodView):
    @check_permission(ResourceEnum.PLAN, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    def get(self, oae_id):
        return jsonify({
            "prioritized_payload": f_prioritized_subdimensions(oae_id),
            "percentage": f_percentage_plan(oae_id)
        }), 200


@blp.route("/entity/initiative_oae/<string:oae_id>")
class PlanCollection(MethodView):
    @check_permission(ResourceEnum.PLAN, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.UPDATE}', request)
    def put(self, oae_id):
        try:
            if plan_disabled := check_plan_availability(oae_id):
                return plan_disabled
            data = request.get_json()
            update_initiative_oae(data)
            f_status_check(data.get("initiative_oae_id"))
            return jsonify({
                "prioritized_payload": f_prioritized_subdimensions(oae_id),
                "percentage": f_percentage_plan(oae_id)
            }), 200
        except Exception as e:
            logging.error(f"Failed to update initiatives_oaes: {str(e)}")
            return jsonify({"error": f"Internal Server Error"}), 500


@blp.route("/entity/activity_milestone/<string:oae_id>")
class PlanCollection(MethodView):
    @check_permission(ResourceEnum.PLAN, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.CREATE}', request)
    def post(self, oae_id):
        try:
            if plan_disabled := check_plan_availability(oae_id):
                return plan_disabled
            data                = request.get_json()
            initiative_oae_id   = data.get("initiative_oae_id")
            parent_id           = data["parent_id"]
            update_initiative_oae(data)
            next_sequence = db.session.execute(
                text("""
                    SELECT COALESCE(MAX(am."sequence"), 0) + 1
                    FROM plan.activities_milestones am
                    WHERE am.initiative_oae_id = :initiative_oae_id
                    AND am.parent_id = :parent_id
                """),
                {"initiative_oae_id": initiative_oae_id, "parent_id": parent_id}
            ).scalar()

            new_activity = ActivityMilestoneModel(
                name=data["name"],
                parent_id=parent_id,
                initiative_oae_id=initiative_oae_id,
                start_date=data.get("start_date"),
                end_date=data.get("end_date"),
                sequence=next_sequence
            )
            db.session.add(new_activity)
            db.session.commit()
            f_status_check(initiative_oae_id)
            return jsonify({
                "prioritized_payload": f_prioritized_subdimensions(oae_id),
                "percentage": f_percentage_plan(oae_id)
            }), 200
        except Exception as e:
            logging.error(f"Failed to create activity: {str(e)}")
            return jsonify({"error": f"Internal Server Error"}), 500


    @check_permission(ResourceEnum.PLAN, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.UPDATE}', request)
    def put(self, oae_id):
        try:
            if plan_disabled := check_plan_availability(oae_id):
                return plan_disabled
            data                = request.get_json()
            activity_id         = data.get("activity_id")
            initiative_oae_id   = data.get("initiative_oae_id")
            update_initiative_oae(data)
            activity_instance = ActivityMilestoneModel.query.get(activity_id)
            if not activity_instance:
                return jsonify({"error": "Activity not found"}), 404

            activity_instance.start_date = data.get("start_date")
            activity_instance.end_date   = data.get("end_date")
            db.session.commit()
            f_status_check(initiative_oae_id)
            return jsonify({
                "prioritized_payload": f_prioritized_subdimensions(oae_id),
                "percentage": f_percentage_plan(oae_id)
            }), 200
        except Exception as e:
            logging.error(f"Failed to update activity: {str(e)}")
            return jsonify({"error": f"Internal Server Error"}), 500


    @check_permission(ResourceEnum.PLAN, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.DELETE}', request)
    def delete(self, oae_id):
        try:
            if plan_disabled := check_plan_availability(oae_id):
                return plan_disabled
            data              = request.get_json()
            activity_id       = data.get("activity_id")
            initiative_oae_id = data.get("initiative_oae_id")

            activity_instance = ActivityMilestoneModel.query.get(activity_id)
            if not activity_instance:
                return jsonify({"error": "Activity not found"}), 404

            db.session.delete(activity_instance)
            db.session.commit()
            f_status_check(initiative_oae_id)
            return jsonify({
                "prioritized_payload": f_prioritized_subdimensions(oae_id),
                "percentage": f_percentage_plan(oae_id)
            }), 200
        except Exception as e:
            logging.error(f"Failed to delete activity: {str(e)}")
            return jsonify({"error": f"Internal Server Error"}), 500


@blp.route("/entity/initiative_catalogs")
class PlanCollection(MethodView):
    @check_permission(ResourceEnum.PLAN, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    def get(self):
        try:
            estimated_costs  = db.session.execute(text("SELECT * FROM plan.v_estimated_costs")).fetchall()
            responsible_area = db.session.execute(text("SELECT * FROM plan.v_responsible_area")).fetchall()
            return {
                "v_estimated_costs": [dict(row._mapping) for row in estimated_costs],
                "v_responsible_area": [dict(row._mapping) for row in responsible_area]
            }
        except Exception as e:
            logging.error(f"Failed to obtain initiative_catalogs: {str(e)}")
            return jsonify({"error": f"Internal Server Error"}), 500


@blp.route("/entity/download-plan/<string:oae_id>/<string:period_id>")
class PlanCollection(MethodView):
    @check_permission(ResourceEnum.PLAN, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    def get(self, oae_id, period_id):
        try:
            is_draft = "isDraft" in request.args
            download_plan = DOWNLOAD_PLAN()
            return download_plan.generate_prioritized_subdimensions_pdf(oae_id, period_id, is_draft)
        except Exception as e:
            logging.error("An error occurred while creating the prioritized subdimensions PDF: %s", e)
            return jsonify({"error": f"Internal Server Error"}), 500


@blp.route("/entity/oae/state/plan/<string:oae_id>")
class PlanCollection(MethodView):
    @check_permission(ResourceEnum.PLAN, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.CREATE}', request)
    def put(self, oae_id):
        try:
            role   = request.headers.get('x-rol-name')
            if role == 'admin_institucional':
                if plan_disabled := check_plan_availability(oae_id):
                    return plan_disabled
                # res_period = db.session.execute(
                #     text("SELECT * FROM public.f_update_period_state(:oae_id,:now_date)"),
                #     {"oae_id": oae_id, "now_date": now_date}
                # )
                # resul_p = res_period.fetchone()[0]
                #-----------------------------Validate send plan--------------------------------------------------------#
                validate_plan = f_percentage_plan(oae_id)
                if validate_plan == 100:
                    res_plan = db.session.execute(
                        text("SELECT * FROM public.f_update_plan_state(:oae_id,:now_date)"),
                        {"oae_id": oae_id, "now_date": current_time()}
                    )
                    result_pp = res_plan.fetchone()[0]
                    db.session.commit()
                    #---------------------------Insert into oae_objetive------------------------------------------------#
                    data          = request.get_json()
                    objetive_text = data.get("objetive")
                    oae_objetive_instance = OaeObjetiveModel.query.filter_by(oae_id=oae_id).first()

                    if oae_objetive_instance is None:
                        new_oae_objetive = OaeObjetiveModel(oae_id=oae_id, objetive=objetive_text)
                        db.session.add(new_oae_objetive)
                    else:
                        oae_objetive_instance.objetive = objetive_text
                    db.session.commit()
                    #-----------------------------OTF-------------------------------------------------------------------#
                    notification = notification_by_stage_type(oae_id,'E2')
                    otf = OTF()
                    otf._render_and_upload_otf(oae_id, notification, 'E2')
                    #------------------------------Send notification----------------------------------------------------#
                    send_notification(oae_id, notification)
                else:
                    result_pp = 404
                return jsonify({"code": result_pp,"message": "success"}), 200
            else:
                return jsonify({"message": "Perfil no habilitado para enviar"}), 400
        except Exception as e:
            logging.error(f"Error calling function f_update_plan_state: {e}")
            return jsonify({"error": f"Internal Server Error"}), 500


@blp.route("/entity/oae/objetive/<string:oae_id>")
class PlanCollection(MethodView):
    @check_permission(ResourceEnum.PLAN, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    def get(self, oae_id):
        try:
            oae_objetive_instance = OaeObjetiveModel.query.filter_by(oae_id=oae_id).first()
            if not oae_objetive_instance or oae_objetive_instance is None:
                return {
                    "objetive": ""
                }
            else: 
                return {
                    "objetive": oae_objetive_instance.objetive
                }
        except Exception as e:
            logging.error("An error occurred while retrieving the OAE objective:", e)
            return jsonify({"error": f"Internal Server Error"}), 500

