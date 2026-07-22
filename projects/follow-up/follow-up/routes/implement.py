import os
import json
import logging
from config.db import db
from pathlib import Path
from datetime import datetime
from flask import jsonify, request
from flask.views import MethodView
from flask_smorest import Blueprint
from sqlalchemy import text, cast, Date
from check_permission import check_permission
from helpers.utils import (
    f_prioritized_subdimensions, get_dimensions, get_milestones_by_year, get_user_full_name, 
    f_implement_status, process_and_upload_to_s3, has_other_active_milestones, f_period_state, 
    f_update_implementation_status, get_stage3_summary, current_time, extract_header_credentials)
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum
from models import (
    OaeObjetiveModel,
    PeriodModel,
    PeriodImplementationModel,
    PeriodPlanModel,
    ActivityCatalogModel,
    ActivityMilestoneModel,
    OaeModel,
    OaeImplementationProgressModel
)
from helpers.file_manager_s3 import FileManagerS3 as filemanagers3
from sqlalchemy.orm.attributes import flag_modified
from reports.generate_implementation import IMPLEMENTATION


blp = Blueprint("Implement", __name__, description="Implement")


@blp.route("/entity/milestones/by-year/<string:oae_id>")
class ImplementCollection(MethodView):
    def get(self, oae_id):
        try:
            payload, status_code = get_milestones_by_year(oae_id)
            return jsonify(payload), status_code        
        except Exception as e:
            logging.error(f"Error: {str(e)}")
            return jsonify({"error": "Internal Server Error"}), 500


@blp.route("/entity/implement/implement-catalogs")
class ImplementCollection(MethodView):
    def get(self):
        try:
            queries = {
                "v_status_actividad": 4,
                "v_descripcion_no_aplica": 5,
                "v_descripcion_postergacion": 6
            }
            payload = {}
            stmt = text("""
                SELECT cod_table AS id, des_table AS text 
                FROM plan.plan_catalogs 
                WHERE rel_table = :rel AND active IS TRUE 
                ORDER BY sequence
            """)
            for key, rel_id in queries.items():
                result = db.session.execute(stmt, {"rel": rel_id}).fetchall()
                payload[key] = [{"id": r.id, "text": r.text} for r in result]
            return jsonify(payload), 200
        except Exception as e:
            logging.error(f"error obtaining implementation catalogs: {e}")
            return jsonify({"error": "Internal Server Error"}), 500


@blp.route("/entity/implement/milestone")
class ImplementCollection(MethodView):
    def put(self):
        try:
            oae_id, user_id = extract_header_credentials()
            data    = json.loads(request.form.get('form'))
            file    = request.files.get('file')
            np      = data.get('not_applicable')
            anio    = datetime.fromisoformat(data.get('end_date')).year
            milestone_id = data.get('milestone_id')
            user_json  = {"update_at": current_time() , "user_id": user_id, "user_name": get_user_full_name(user_id)} 
            milestone_instance = ActivityMilestoneModel.query.get_or_404(milestone_id)
            db_response = milestone_instance.response or {}
            if file:
                nf = 'notapplicable' if np else 'etapa3'
                type_ = 'filename_notapplicable' if np else 'filename'
                filename, error = process_and_upload_to_s3(oae_id, file, nf)
                if error: return jsonify({'message': error['message']}), error['status']
                db_response[type_] = filename        

            if data.get("justification"):
                db_response["justification"] = data.get("justification")
            else:
                db_response.pop('justification', None)
                milestone_instance.completed = False 

            if np: db_response["adequacy_status"] = data.get("adequacy_status")
                        
            milestone_instance.response = db_response
            milestone_instance.updated_by = user_json
            flag_modified(milestone_instance, "response") 
            
            activities_data = data.get('activities', [])
            act_ids = [a.get('activity_id') for a in activities_data]
            db_activities = ActivityMilestoneModel.query.filter(ActivityMilestoneModel.id.in_(act_ids)).all()
            act_map = {str(a.id): a for a in db_activities}
            for act in activities_data:
                act_id   = str(act.get('activity_id'))
                instance = act_map.get(act_id)
                act_res  = dict(instance.response or {})
                instance.updated_by = user_json
                if np: instance.completed = act.get("completed")
                else:
                    sel_st = act.get("selected_status")
                    if sel_st: 
                        instance.completed = True
                        act_res["selected_status"] = str(sel_st)
                    else: 
                        instance.completed = False
                instance.response = act_res
                flag_modified(instance, "response")
            db.session.commit()
            f_implement_status(act_ids[0])
            f_update_implementation_status(data.get('initiative_oae_id'), anio)
            payload, status_code = get_milestones_by_year(oae_id)
            return jsonify(payload), status_code  
        except Exception as e:
            db.session.rollback()
            logging.error(f"Error: {str(e)}")
            return jsonify({"error": "Internal Server Error"}), 500



@blp.route("/entity/implement/milestone/postponed")
class ImplementCollection(MethodView):
    def put(self):
        try:  
            oae_id, user_id = extract_header_credentials()
            data    = json.loads(request.form.get('form'))
            file    = request.files.get('file')
            filename_postponed = None

            res = f_period_state(oae_id, request.headers.get('x-rol-name'))
            if not res.get("stages").get("stg_impl_postpone"):
                return jsonify({'message': 'No se puede postponer este hito.'}), 500

            if data.get("type_milestone")!= 'Final':
                return jsonify({'message': 'No se puede postponer un hito intermedio.'}), 500
            
            milestone_id = data.get("milestone_id")
            milestone_instance = ActivityMilestoneModel.query.get_or_404(milestone_id)

            result = has_other_active_milestones(oae_id, milestone_id)
            if not result:
                return jsonify({"message":'Debe quedar al menos un hito final no pospuesto para el año en curso.'}), 500

            end_date   =  milestone_instance.end_date 
            milestone_instance.postponed = data.get('postponed')
            res = dict(milestone_instance.response or {})
            res['adequacy_status'] = data.get('adequacy_status')

            if file:
                filename, error = process_and_upload_to_s3(oae_id, file, 'filename_postponed')
                if error: return jsonify({'message': error['message']}), error['status']
                else: res['filename_postponed'] = filename

            milestone_instance.response = res
            milestone_instance.end_date = end_date.replace(year=end_date.year + 1, month=12, day=31, hour=23, minute=59, second=59)
            milestone_instance.prev_mil_date = end_date

            milestone_instance.updated_by = {"update_at": current_time(), "user_id": user_id,"user_name": get_user_full_name(user_id)}

            activity_ids = [act.get('activity_id') for act in data.get('activities', [])]
            ActivityMilestoneModel.query.filter(
                ActivityMilestoneModel.id.in_(activity_ids)
            ).update({
                "prev_mil_date": ActivityMilestoneModel.end_date,
                "end_date": milestone_instance.end_date,
                "updated_by": milestone_instance.updated_by
            }, synchronize_session=False)
            db.session.commit()
            f_implement_status(activity_ids[0]) 
            f_update_implementation_status(data.get('initiative_oae_id'), end_date.year)
            payload, status_code = get_milestones_by_year(oae_id)
            return jsonify(payload), status_code  
        except Exception as e:
            logging.error(f"Error: {str(e)}")
            return jsonify({"error": "Internal Server Error"}), 500



@blp.route("/entity/implement/progress")
class ImplementCollection(MethodView):
    def put(self):
        try:
            data = request.get_json()
            oip  = OaeImplementationProgressModel.query.filter_by(oae_id=data.get("oae_id")).first()
            if oip:
                for key, value in data.items():
                    if value is not None and value!= "":
                        setattr(oip, key, value)
                db.session.commit()
                return jsonify({"message": "Actualizado correctamente."}), 200
            else:
                db.session.add(OaeImplementationProgressModel(**data))
                db.session.commit()
                return jsonify({"message": "Registro creado exitosamente."}), 201
        except Exception as e:
            logging.error(f"Error: {str(e)}")
            return jsonify({"error": "Internal Server Error"}), 500


@blp.route("/entity/implement/summary/<string:oae_id>")
class ImplementCollection(MethodView):
    def get(self, oae_id):
        try:
            e3_summary = get_stage3_summary(oae_id)
            if e3_summary: return jsonify(e3_summary), 200 
            else: return jsonify({"error": "Internal Server Error"}), 500
        except Exception as e:
            return jsonify({"error": "Internal Server Error"}), 500


@blp.route("/entity/implement/delete-file/<string:milestone_id>")
class ImplementCollection(MethodView):
    def delete(self, milestone_id):
        try:
            milestone_instance = ActivityMilestoneModel.query.get_or_404(milestone_id)
            oae_id, user_id = extract_header_credentials()
            file_key        = request.args.get('file')
            initiative_oae  = request.args.get('initiative_oae_id')
            activity_id     = request.args.get('activity_id')
            response        = milestone_instance.response or {}
            filename        = response.get(file_key)
            directory       = f"{os.environ.get('AWS_FORM_DIRECTORY')}/{filename}"
            filemanager     = filemanagers3()
            filemanager.delete_file(directory)
            if not filemanager.file_exists(directory):
                response.pop(file_key)
                milestone_instance.response = response
                flag_modified(milestone_instance, "response") 
                milestone_instance.completed = False 
                db.session.commit()
                f_implement_status(activity_id)
                f_update_implementation_status(initiative_oae, request.args.get('anio'))
            else:
                return jsonify({'message': 'Error al eliminar el archivo'}), 500
            payload, status_code = get_milestones_by_year(oae_id)
            return jsonify(payload), status_code  
        except Exception as e:
            db.session.rollback() 
            logging.error(f"Error: {str(e)}")
            return jsonify({"error": "Internal Server Error"}), 500


@blp.route("/entity/implement/download-file/<string:milestone_id>")
class ImplementCollection(MethodView):
    def get(self, milestone_id):
        try:
            milestone_instance = ActivityMilestoneModel.query.get_or_404(milestone_id)
            if milestone_instance:
                file_key = request.args.get('file')
                response = milestone_instance.response or {}
                if response:
                    filename = response.get(file_key)
                    if filename:
                        directory   = f"{os.environ.get('AWS_FORM_DIRECTORY')}/{filename}"
                        filemanager = filemanagers3()
                        upload_flag, url = filemanager.presigned_file_url(directory)
                        if upload_flag:
                            return jsonify({'message': 'Url prefirmada obtenida exitosamente', 'download_url': url}), 200
                        else:
                            return jsonify({'message': 'Error al obtener url prefirmada', 'download_url': None}), 500
                    else: return jsonify({'message': 'No se encontró el archivo', 'download_url': None}), 500
            else:
                return jsonify({'message': 'Id no encontrado, no se puede generar la url', 'download_url': None}), 404
        except Exception as e:
            logging.error(f"Error: {str(e)}")
            return jsonify({"error": "Internal Server Error"}), 500



@blp.route("/entity/implement/home/statistics/<string:oae_id>")
class ImplementCollection(MethodView):
    def get(self, oae_id):
        try:
            ################## Progress Dimension (Horizontal Bar Chart) ################
            progress_dimension = []; completed_initiatives = None
            query_1 = text("""
                select 
                    d.name as dimension,
                    SUM(CASE WHEN io.id is not null THEN 1 ELSE 0 END) as total,
                    SUM(CASE WHEN io.completed_single is true THEN 1 ELSE 0 END) as completed,
                    case 
                        WHEN (SUM(CASE WHEN io.completed_single is true THEN 1 ELSE 0 END)) > 0 then 
                            ((SUM(CASE WHEN io.completed_single is true THEN 1 ELSE 0 END) * 100) / SUM(CASE WHEN io.id is not null THEN 1 ELSE 0 END))
                        else 
                            0
                    end as percentage
                from plan.dimensions d 
                join plan.instruments i on i.dimension_id = d.id 
                join plan.subdimensions s on s.instrument_id = i.id
                join plan.subdimensions_scores_oaes sso on sso.subdimension_id = s.id
                join plan.initiatives_oaes io on io.subdimension_id = s.id and io.oae_id = sso.oae_id 
                where
                    d.deleted_at is null 
                    and i.deleted_at is null 
                    and s.deleted_at is null 
                    and sso.deleted_at is null 
                    and sso.not_applicable is false
                    and sso.oae_id = :oae_id
                group by d.name
                """)
            result_1 = db.session.execute(query_1, {"oae_id": oae_id}).fetchall()
            if result_1:
                for row in result_1:
                    progress_dimension.append({
                        "label": f"{row[0]}",
                        "value": f"{row[3]}%"
                    })
            ####################### Completed Initiatives (Doughnut) #####################
            query_2 = text("""
                SELECT 
                    oae_id,
                    SUM( CASE WHEN io.id is not null THEN 1 ELSE 0 END ) as total,
                    SUM( CASE WHEN io.completed_single is true THEN 1 ELSE 0 END) as total_completed
                FROM plan.initiatives_oaes io 
                WHERE oae_id = :oae_id
                GROUP BY oae_id;
            """)
            result_2   = db.session.execute(query_2, {"oae_id": oae_id}).fetchone()
            if result_2:
                percentage = round((result_2.total_completed * 100) / result_2.total) if result_2 else 0

                completed_initiatives = {'quantity': result_2.total, 'percentage': percentage}

            ################ completed_milestone (Stacked Bar Chart) ##############
            labels_3 = [];completed_values_3 = [];remaining_values_3 = []

            query_3 = text("""
                SELECT 
                    EXTRACT(YEAR FROM m.end_date)::integer AS year,
                    COUNT(*) AS total_committed,
                    COUNT(*) FILTER (WHERE m.completed = true) AS total_completed
                FROM plan.activities_milestones m
                WHERE m.type_id = 2 
                  AND m.initiative_oae_id IN (
                      SELECT id 
                      FROM plan.initiatives_oaes 
                      WHERE oae_id = :oae_id
                  )
                GROUP BY year
                ORDER BY year;
            """)
            result_3 = db.session.execute(query_3, {"oae_id": oae_id}).fetchall()
            if result_3:
                for row in result_3:
                    labels_3.append(f"Año {row.year}")
                    completed_values_3.append(row.total_completed)
                    remaining_values_3.append(row.total_committed - row.total_completed)

            completed_milestone = {
                "labels": labels_3,
                "datasets": [
                    {
                        "label": "Total de Hitos Cumplidos",
                        "data": completed_values_3,
                        "backgroundColor": "#282199",
                        "borderRadius": 0
                    },
                    {
                        "label": "Total de hitos sin iniciar",
                        "data": remaining_values_3,
                        "backgroundColor": "#bbdefb",
                        "borderRadius": {
                            "topLeft": 15,
                            "topRight": 15,
                            "bottomLeft": 0,
                            "bottomRight": 0
                        },
                        "borderSkipped": False
                    }
                ]
            }

            sql_last_update = text(""" SELECT MAX(am.update_at) FROM plan.activities_milestones am 
                                    JOIN plan.initiatives_oaes io ON am.initiative_oae_id = io.id 
                                    WHERE io.oae_id = :oae_id AND am.updated_by IS NOT null """)

            last_update = db.session.execute(sql_last_update, {"oae_id": oae_id}).scalar()
            return jsonify({
                "progress_dimension": progress_dimension,
                "completed_initiatives": completed_initiatives,
                "completed_milestone" : completed_milestone,
                "last_update": last_update if last_update else None
            }), 200
        except Exception as e:
            logging.error(f"Error: {str(e)}")
            return jsonify({"error": "Internal Server Error"}), 500


@blp.route("/entity/implement/download-implementation/<string:oae_id>")
class ImplementCollection(MethodView):
    def get(self, oae_id):
        try:
            is_draft = "isDraft" in request.args
            return IMPLEMENTATION()._render_implementation(oae_id, is_draft)
        except Exception as e:
            logging.error(f"Error: {str(e)}")
            return jsonify({"error": f"Internal Server Error"}), 500


@blp.route("/entity/implement/milestone/cancel/postponed")
class ImplementCollection(MethodView):
    def put(self):
        try:  
            oae_id, user_id = extract_header_credentials()
            data            = json.loads(request.form.get('form'))
            milestone       = ActivityMilestoneModel.query.get_or_404(data.get("milestone_id"))
            activity_ids    = [a['activity_id'] for a in data.get('activities')]
            updated_by      = {"update_at": current_time(), "user_id": user_id,"user_name": get_user_full_name(user_id)}
            filemanager     = filemanagers3()

            response = milestone.response
            if response and 'filename_postponed' in response:
                filename = f"{os.environ.get('AWS_FORM_DIRECTORY')}/{response.get('filename_postponed')}"
                if filemanager.file_exists(filename):
                    filemanager.delete_file(filename)

            changes = {
                "end_date": milestone.prev_mil_date,
                "prev_mil_date": None,
                "response": None,
                "postponed": False,
                "updated_by": updated_by
            }
            for key, value in changes.items():
                setattr(milestone, key, value)

            if activity_ids:
                ActivityMilestoneModel.query.filter(
                    ActivityMilestoneModel.id.in_(activity_ids)
                ).update(changes, synchronize_session=False)

                f_implement_status(activity_ids[0])
            db.session.commit()
            f_update_implementation_status(data.get('initiative_oae_id'), milestone.end_date.year)
            payload, status_code = get_milestones_by_year(oae_id)
            return jsonify(payload), status_code  
        except Exception as e:
            db.session.rollback()
            logging.error(f"Error: {str(e)}")
            return jsonify({"error": "Internal Server Error"}), 500



