from flask import request, jsonify, make_response, send_file
from flask.views import MethodView
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import text
from check_permission import check_permission
from flask_smorest import Blueprint, abort
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum
from config.db import db
from dto import PeriodSchema, PeriodOaeSchema
from models import (
    InitiativeModel,
    PeriodModel,
    PeriodOaeModel,
    PeriodPlanModel,
    PeriodImplementationModel,
    JobErrorModel
)
from helpers.utils import unbound, insert_period_oae_data, current_time
import pandas as pd
import os
from datetime import datetime
import pytz
import logging
from jobs.scheduler import scheduler
from jobs.period_jobs import new_job, notify_period_created, process_period_end

logging.basicConfig(format='%(asctime)s | %(levelname)s: %(message)s', level=logging.INFO)
blp = Blueprint("Period", __name__, description="Period")


@blp.route("/entity/period/law/<string:law_id>")
class PeriodCollection(MethodView):
    @check_permission(ResourceEnum.PERIOD, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, PeriodSchema(many=True))
    def get(self, law_id):
        """ List Period """
        try:
            period = (PeriodModel.query .filter(PeriodModel.law_id == law_id).order_by(PeriodModel.start.desc()).all())
            return period
        except Exception as e:
            return []

    @check_permission(ResourceEnum.PERIOD, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.CREATE}', request)
    @blp.arguments(PeriodSchema)
    @blp.response(201)
    def post(self, args, law_id):
        try:
            period = PeriodModel(**args)        
            db.session.add(period)
            db.session.commit()
            response = insert_period_oae_data(period.id, args)
            if response['status']!= 'success':
                logging.error(f"Error in insert_period_oae_data: {str(response)}")
                return jsonify({"error": f"Internal Server Error"}), 500
            else:
                try:
                    new_job(notify_period_created, period, period.start)
                    new_job(process_period_end, period, period.end)
                except Exception as e:
                    logging.error(f"Error in worker period: {str(e)}")
                    job_error = JobErrorModel(period_id=period.id, error=str(e))        
                    db.session.add(job_error)
                    db.session.commit()
            return jsonify(period.id)
        except Exception as e:
            logging.error(f"Error in POST period: {str(e)}")
            return jsonify({"error": f"Internal Server Error"}), 500


@blp.route("/entity/period/<string:period_id>")
class PeriodCollection(MethodView):
    @check_permission(ResourceEnum.PERIOD, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ONE}', request)
    @blp.response(200, PeriodSchema)
    def get(self, period_id):
        period_instance = PeriodModel.query.get_or_404(period_id)
        return period_instance

    @check_permission(ResourceEnum.PERIOD, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.UPDATE}', request)
    @blp.arguments(PeriodSchema)
    @blp.response(200, PeriodSchema)
    def put(self, item_data, period_id):
        try:
            response = insert_period_oae_data(period_id, item_data)
            if response['status']!= 'success':
                return jsonify({"error": f"Internal Server Error"}), 500

            item = PeriodModel.query.get_or_404(period_id)
            if item:
                item.name        = item_data["name"]
                item.description = item_data["description"]
                item.start       = item_data["start"]
                item.end         = item_data["end"]
                #item.law_id      = item_data["law_id"]
                item.stages      = item_data["stages"]
            else:
                return jsonify({"message": "Item no actualizado."}), 400
            db.session.commit()
            return item
        except Exception as e:
            logging.error(f"Error aquí: {str(e)}")
            return jsonify({"error": f"Internal Server Error"}), 500


    @check_permission(ResourceEnum.PERIOD, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.DELETE}', request)
    def delete(self, period_id):
        period_instance = PeriodModel.query.get_or_404(period_id)
        period_instance.delete()
        db.session.commit()
        return jsonify({"message": "Periodo eliminado."}), 200


@blp.route("/entity/period/download-file")
class PeriodReport(MethodView):
    @check_permission(ResourceEnum.PERIOD, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.REPORT_DOWNLOAD}', request)
    def get(self):
        """ Downloads all Periods in XLSX format """
        period_data = PeriodModel.query.all()
        periods = []
        for period in period_data:
            for initiative in period.initiatives:
                period_dict = {
                    'Nombre del período': period.name,
                    'Fecha inicio': period.start.date(),
                    'Hora inicio': period.start.time(),
                    'Fecha término': period.end.date(),
                    'Hora término': period.end.time(),
                    'Iniciativa': initiative.name,
                    'A': "SI" if "A" in [oae_group.name for oae_group in initiative.oae_groups] else "NO",
                    'B': "SI" if "B" in [oae_group.name for oae_group in initiative.oae_groups] else "NO",
                    'C': "SI" if "C" in [oae_group.name for oae_group in initiative.oae_groups] else "NO"
                }
                periods.append(period_dict)

        df = pd.DataFrame(periods)

        excel_file = 'period_data.xlsx'
        df.to_excel(excel_file, index=False)

        response = make_response(send_file(excel_file, as_attachment=True))
        response.headers['Content-Disposition'] = f'attachment; filename={excel_file}'
        response.headers['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'

        try:
            return response
        finally:
            os.remove(excel_file)

@blp.route("/entity/progress/periodo_oae/periodo_id/<string:periodo_id>")
class PeriodProgressCollection(MethodView):
    @check_permission(ResourceEnum.PERIOD, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    #@blp.response(200, PeriodOaeSchema(many=True))
    def get(self, periodo_id):
        try:
            period = PeriodModel.query.get(periodo_id)
            result = db.session.execute(
                text("SELECT * FROM public.f_get_progress_period(:_period_id, :_law_id)"),
                {"_period_id": periodo_id, "_law_id": period.law_id}
            ).scalar()
            if not result:
                return jsonify({"message": "No se encontraron periodos"}), 404
            return jsonify(result), 200
        except Exception as e:
            logging.error(f"Error executing function: public.f_get_progress_period: {str(e)}")
            return jsonify({"error": f"Internal Server Error"}), 500



@blp.route("/entity/progress/periodo_oae/id")
class PeriodProgressCollection(MethodView):
    @check_permission(ResourceEnum.PERIOD, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.UPDATE}', request)
    @blp.response(200, PeriodOaeSchema(many=False))
    def put(self):
        try:
            data = request.get_json()
            stage_mapper = {
                            'form': PeriodOaeModel,
                            'plan': PeriodPlanModel,
                            'implement': PeriodImplementationModel 
                        }
            for  stage, model in stage_mapper.items():
                item = model.query.filter(model.oae_id == data.get('oae_id'), model.period_id == data.get('period_id')).one_or_none()
                if item:
                    state = item.period_oae_state_id
                    if state == 1: item.period_oae_state_id = 3; item.sent_at = current_time();
                    if state == 3: item.period_oae_state_id = 1; item.sent_at = None;
            db.session.commit()
            return jsonify({"message": "Etapas actualizadas correctamente."}), 200
        except Exception as e:
            logging.error(f"Error: {str(e)}")
            return jsonify({"error": f"Internal Server Error"}), 500