import uuid
import logging
import requests
from config.db import db
from pathlib import Path
import pytz, os, tempfile
from models import (
    SubgroupModel,
    PeriodOaeModel,
    OaeSubgroupModel,
    PeriodModel,
    ResponsesModel,
    OaeModel,
    PeriodPlanModel,
    PeriodImplementationModel,
    InitiativeOaeModel,
    OaeObjetiveModel
    )
from datetime import datetime
from dotenv import load_dotenv
from sqlalchemy import text, create_engine
from flask import request,jsonify, make_response, abort
from helpers.file_manager_s3 import FileManagerS3 as filemanagers3


def insert_period_oae_data(period_id, data):
    try:
        stages = data.get('stages', {})
        params = {
            'period_id': period_id,
            'plans': stages.get('plans', []),
            'forms': stages.get('forms', []),
            'implementations': stages.get('implementations', [])
        }
        result = db.session.execute(
            db.text(""" SELECT public.f_insert_period_subgroup(:period_id, :plans, :forms, :implementations)"""),
            params 
        ).scalar()
        db.session.commit()
        return result
    except Exception as e:
        db.session.rollback()
        logging.error(f"Error calling SQL function 'public.f_insert_period_subgroup': {str(e)}")



def f_registry_previous_responses(law_id, period_id):
    try:
        result = db.session.execute(
            text("SELECT * FROM public.f_registry_previous_responses(:law_id, :period_id)"),
            {"law_id": law_id, "period_id": period_id}
        )
        return result.fetchall()
    except Exception as e:
        print(f"Error executing the function f_registry_previous_responses: {e}")
        return None


def unbound(model, instance, id_attr_name: str, instance_id = None) -> list:
    """
    Unbind relationships associated with a model instance and delete them.
    Must be used inside an sqlalchemy session

    :param model: The model class.
    :param instance: The instance of the model containing the ID.
    :param id_attr_name: The name of the attribute in the model that stores the ID.
    :param instance_id: The ID passed directly without the instance.
    """
    to_unbound = model.query.filter(
        getattr(model, id_attr_name) == (instance_id or instance.id)
    ).all()
    deleted_id_list = []
    for obj in to_unbound:
        deleted_id_list.append(obj.id)
        obj.delete()
    return deleted_id_list


def valid_period_admin():
    try:
        now   = current_time()
        query = (db.session.query(PeriodModel).filter(PeriodModel.start < now).filter(PeriodModel.end > now).count())
        return query
    except Exception as e:
        logging.info(f"Error en consulta de periodo admin- {e}")
        return -1


def insert_answers_to_db(oae, user_id, user_name, response, form_id, rol_name):
    try:
        for item in response:
            response_query = ResponsesModel.query.filter(
                ResponsesModel.oae_id == oae,
                ResponsesModel.question_id == item["question_id"])

            if not item.get("items") or item["type"] == "alternatives_checkbox":
                response_query.delete()
            response_to_update = response_query.first()
            for answer_item in item.get("items", []):
                answer_item["oae_id"] = oae
                answer_item.pop("type", None)
                answer_item.pop("value", None)
                answer_item["meta_data"] = answer_item.pop("metadata", None)

                if response_to_update is None or item["type"] == "alternatives_checkbox":
                    new_response = ResponsesModel(**answer_item)
                    db.session.add(new_response)
                else:
                    response_to_update.index_question = answer_item["index_question"]
                    response_to_update.weighing = answer_item["weighing"]
                    response_to_update.meta_data = answer_item["meta_data"]

        db.session.commit()
        db.session.execute(
            text("SELECT * FROM public.f_registry_percentage(:form_id,:oae_id,:user_id,:user_name,:now,:rol_name)"),
            {"form_id": form_id, "oae_id": oae, "user_id": user_id, "user_name": user_name, "now": current_time(), "rol_name": rol_name}
        )
        db.session.commit()
        return jsonify({"message": "Respuestas ingresadas correctamente"}), 200
    except Exception as e:
        logging.error(e)
        return jsonify({"message": "Ha ocurrido un error al insertar las respuestas"}), 500


def get_user_full_name(user_id):
    try:
        load_dotenv()
        db_url_authorizer = os.getenv("DATABASE_URL_AUTHORIZER")
        engine_authorizer = create_engine(db_url_authorizer)
        with engine_authorizer.connect() as conn:
            query = text("""
                SELECT nombres, apellido_paterno
                FROM users
                WHERE id = :user_id
            """)
            result = conn.execute(query, {"user_id": user_id}).mappings().fetchone()
        return f"{result['nombres'].strip()} {result['apellido_paterno'].strip()}"
    except Exception as e:
        logging.error(f"Error: {str(e)}")


def get_form_oae(oae_id, form_id):
    try:
        response_instance = db.session.execute(
            text("SELECT public.f_get_form_for_oae(:form_id, :oae_id) AS data"),
            {"form_id": form_id, "oae_id": oae_id})

        result = next(response_instance, None)
        if result is None or result.data is None:
            return jsonify({"message": "Formulario no encontrado o no autorizado"}), 404
    
        form_data = result.data
   
        if form_data["section"] is None:
            form_data["section"] = []
        else:
            for section_item in form_data["section"]:
                if section_item["question"] is None:
                    section_item["question"] = []
                else:
                    for question_item in section_item["question"]:
                        if question_item["responses"] is None:
                            question_item["responses"] = []
                        if question_item["item"] is None:
                            question_item["item"] = []

        return jsonify(form_data), 200
    except Exception as e:
        logging.error(f"Error get_form_oae(): {e}")
        return jsonify({"message": "Error al obtener el formulario"}), 404


def get_otf_filename(oae_id, stage):
    now      = datetime.now(pytz.timezone('Chile/Continental'))
    oae      = db.session.query(OaeModel).filter(OaeModel.id == oae_id).first()
    codigo   = oae.codigo.replace("-", "")
    new_uuid = uuid.uuid4()
    id_      = str(new_uuid).split('-')[-1]
    filename = f"{codigo}_otf_{stage}_{now.year}_{now.month}_{id_}.pdf"
    return filename


def f_score_subdimensions(oae_id):
    try:
        result = db.session.execute(
            text("SELECT * FROM plan.f_score_subdimensions(:oae_id)"),
            {"oae_id": oae_id}
        )
        res = result.fetchone()[0]
        if 'error' in res:  return jsonify(res), 500
        else: return jsonify(res), 200
    except Exception as e:
        logging.error(f"Error executing function: f_score_subdimensions: {str(e)}")
        return jsonify({"error": f"Internal Server Error"}), 500


def f_prioritized_subdimensions(oae_id):
    try:
        result = db.session.execute(
            text("SELECT * FROM plan.f_prioritized_subdimensions(:oae_id)"),
            {"oae_id": oae_id}
        )
        res = result.fetchone()[0]
        if 'error' in res: return []
        else: return res
    except Exception as e:
        logging.error(f"Error executing function: f_prioritized_subdimensions: {str(e)}")
        return jsonify({"error": f"Internal Server Error"}), 500


def f_status_check(initiative_oae_id):
    try:
        db.session.execute(
            text("SELECT * FROM plan.f_status_check(:initiative_oae_id)"),
            {"initiative_oae_id": initiative_oae_id}
        )
        db.session.commit()
    except Exception as e:
        logging.error(f"Error executing function: f_status_check: {str(e)}")


def f_percentage_plan(oae_id):
    try:
        result = db.session.execute(
            text("SELECT * FROM plan.f_registry_percentage_plan(:oae_id)"),
            {"oae_id": oae_id}
        )
        db.session.commit()
        return result.fetchone()[0]
    except Exception as e:
        logging.error(f"Error executing function: f_registry_percentage_plan: {str(e)}")


def notification_by_stage_type(oae_id, stage_type, period_state, current_time):
    try:
        sent_at = datetime.fromisoformat(current_time)
        if stage_type == 'E1':
            form_data       = period_state.get("form")
            period_state_id = form_data.get("form_state_id") 
        if stage_type == 'E2':
            plan_data       = period_state.get("plan")
            period_state_id = plan_data.get("plan_state_id") 
        if stage_type == 'E3':
            implement_data  = period_state.get("implement")
            period_state_id = implement_data.get("implement_state_id") 

        notification = {'notification_id': f"cierre_periodo_{stage_type}", 'oaes': [period_state['oae_id']], 'sent_date': str(sent_at), 'period_state_id': period_state_id, 'period_id': period_state['period_id'],
                        'bodyParameters': {'institution': period_state['oae_name'], 'period_name': period_state['period_name'],
                                           'date': sent_at.strftime('%d-%m-%Y'),
                                           'hours': sent_at.strftime('%H:%M')}}
        return notification
    except Exception as e:
        logging.error(f"Error in - notification_by_stage_type: {str(e)}")


def f_period_state(oae_id, rol_name):
    try:
        now    = current_time()
        law_id = get_lawid_by_oae(oae_id)
        result = db.session.execute(
            text("SELECT * FROM public.f_period_state(:law_id,:oae_id,:rol_name,:now)"), {"law_id": law_id,"oae_id": oae_id,"rol_name": rol_name,"now": now}
        ) 
        res = result.fetchone()[0]
        return res
    except Exception as e:
        logging.info(f"Error in function: 'public.f_period_state' - {e}")
        return -1

    
def f_period_state_update(period_id, oae_id, now):
    try:
        result = db.session.execute(
            text("SELECT * FROM public.f_period_state_update(:period_id,:oae_id,:now)"), {"period_id": period_id,"oae_id": oae_id,"now": now}
        ) 
        res = result.fetchone()[0]
        db.session.commit()
        return res
    except Exception as e:
        logging.info(f"Error in function: 'public.f_period_state_update' - {e}")
        return -1


def update_initiative_oae(data):
    try:
        initiative_oae_id   = data.get("initiative_oae_id")
        initiative_instance = InitiativeOaeModel.query.get(initiative_oae_id)

        if not initiative_instance:
            return jsonify({"error": "Initiative_oae not found"}), 404

        initiative_instance.cost_id             = data.get("cost_id")
        initiative_instance.responsible_area_id = data.get("responsible_area_id")
        initiative_instance.observation         = data.get("observation")
        initiative_instance.evaltic_code        = data.get("evaltic_code")
        db.session.commit()
    except Exception as e:
        logging.error(f"Failed to update/insert initiatives_oaes: {str(e)}")
        return jsonify({"error": f"Internal Server Error"}), 500


def check_plan_availability(oae_id, rol_name=None):
    rol_name      = rol_name or request.headers.get('x-rol-name')
    plan_disabled = f_period_state(oae_id=oae_id, rol_name=rol_name).get("plan_disabled")
    if plan_disabled == True:
        return jsonify({"message": "No es posible editar plan, el periodo ya no está disponible."}), 422
    elif plan_disabled == -1:
        return jsonify({"message": "Ocurrió una excepción al validar periodo."}), 500


def get_law_full(law_id=None):
    rol_name = request.headers.get('X-ROL-NAME')
    user_id  = request.headers.get('X-USER-ID')
    if not rol_name:
        abort(400, message="Header X-ROL-NAME requerido")
    is_super_admin = rol_name.lower() == "super_admin"
    result = db.session.execute(
        text("SELECT public.f_get_law_full(:user_id, :law_id)"),
        {
            "user_id": None if is_super_admin else user_id,
            "law_id": law_id
        }
    ).scalar()
    return result



def get_lawid_by_oae(oae_id):
    query = text("""
        SELECT s.law_id 
        FROM oae_subgroup os
        JOIN subgroup s ON os.subgroup_id = s.id
        JOIN law l ON s.law_id = l.id
        WHERE os.oae_id = oae_id
        AND os.deleted_at is null 
        AND s.deleted_at is null 
        AND l.deleted_at is null
    """)
    result = db.session.execute(query, {'oae_id': oae_id}).fetchone()
    return str(result.law_id)


def get_institutional_website(oae_id):
    query = text("""
        SELECT 
            r.metadata->>'text_response' AS response
        FROM public.responses r
        JOIN public.question q ON r.question_id = q.id
        WHERE r.oae_id = :oae_id
          AND q.text = 'Sitio web institucional principal'
          AND q.section_id IN (
            SELECT s.id
            FROM public.section s
            WHERE s.form_id IN (
              SELECT fs2.form_id
              FROM public.oae_subgroup os
              JOIN public.form_subgroup fs2 ON os.subgroup_id = fs2.subgroup_id
              JOIN public.form f ON fs2.form_id = f.id
              WHERE os.oae_id = :oae_id
                AND fs2.form_id IN (
                  '1001b315-945b-4575-9a23-0d6ec89361ce',
                  '651b1655-9fcf-4162-b037-298613188c38',
                  '88d70a4d-338c-4185-82d0-03239633203c',
                  'f289d234-f1a8-4c17-80c9-c85bce13e7e8',
                  '53f6bf7d-cf5b-4265-b085-a180793997b6',
                  'c5c9c1e6-eeca-46e1-939b-add22791175d'
                )
            )
          )
    """)
    try:
        result = db.session.execute(query, {"oae_id": oae_id}).scalar()
        return result if result else "NO DEFINIDO"
    except Exception as e:
        print(f"❌ Error al obtener el sitio web institucional: {e}")
        return "NO DEFINIDO"


def get_most_demanded_digital_service(oae_id, case):
    service = 'Nombre del servicio digital más demandado' if case == 1 else 'Nombre del servicio digital más demandado de los Servicios de Vivienda y Urbanización'
    query = text("""
        SELECT 
            r.metadata->>'text_response' AS response
        FROM public.responses r
        JOIN public.question q ON r.question_id = q.id
        WHERE r.oae_id = :oae_id
          AND q.text = :service
          AND q.section_id IN (
            SELECT s.id
            FROM public.section s
            WHERE s.form_id IN (
              SELECT fs2.form_id
              FROM public.oae_subgroup os
              JOIN public.form_subgroup fs2 ON os.subgroup_id = fs2.subgroup_id
              JOIN public.form f ON fs2.form_id = f.id
              WHERE os.oae_id = :oae_id
                AND fs2.form_id IN (
                  '1001b315-945b-4575-9a23-0d6ec89361ce',
                  '651b1655-9fcf-4162-b037-298613188c38',
                  '88d70a4d-338c-4185-82d0-03239633203c',
                  'f289d234-f1a8-4c17-80c9-c85bce13e7e8',
                  '53f6bf7d-cf5b-4265-b085-a180793997b6',
                  'c5c9c1e6-eeca-46e1-939b-add22791175d'
                )
            )
          )
    """)
    try:
        result = db.session.execute(query, {"oae_id": oae_id,  "service": service}).scalar()
        return result if result else "NO DEFINIDO"
    except Exception as e:
        print(f"❌ Error al obtener el servicio digital más demandado: {e}")
        return "NO DEFINIDO"


def get_dimensions(oae_id):
    service_name  = get_most_demanded_digital_service(oae_id,1)
    service_other = get_most_demanded_digital_service(oae_id,2)
    website       = get_institutional_website(oae_id)

    DIMENSIONS = {
        "Soporte Electrónico": {
            "dimension_name": "Soporte Electrónico",
            "instrument_label": "soporte_electronico",
            "description": "La institución aplica el instrumento “Catálogo de Procedimientos Administrativos y otras Tramitaciones (CPAT)”, cuyo objetivo es identificar todos los procedimientos administrativos y otras tramitaciones, para caracterizar a sus usuarios, el servicio entregado a las personas, y monitorear el avance al soporte electrónico."
        },

        "Calidad web del sitio web": {
            "dimension_name": "Calidad web",
            "instrument_label": "calidad_web",
            "description": f"""La institución aplica el instrumento “Pauta de evaluación de sitios web” para evaluar la calidad web del sitio web institucional principal <a href="{website}">{website}</a> en base a un conjunto de estándares de calidad promovidos por Gobierno Digital, organizados en dimensiones e indicadores."""
        },

        "Calidad web del servicio digital": {
            "dimension_name": "Calidad web",
            "instrument_label": "servicio_digital",
            "description": f"""La institución aplica el instrumento “Pauta de evaluación de servicios digitales” para evaluar la calidad web del servicio digital más demandado "{service_name}" en base a un conjunto de estándares de calidad promovidos por Gobierno Digital, organizados en dimensiones e indicadores."""
        },

        "Calidad web del servicio digital (SERVIUs)": {
            "dimension_name": "Calidad web",
            "instrument_label": "servicio_digital_otro",
            "description": f"""La institución aplica el instrumento “Pauta de evaluación de servicios digitales” para evaluar la calidad web del servicio digital más demandado "{service_other}" en base a un conjunto de estándares de calidad promovidos por Gobierno Digital, organizados en dimensiones e indicadores."""
        },

        "Calidad web del servicio digital (SIMPLE)": {
            "dimension_name": "Calidad web",
            "instrument_label": "servicio_digital_simple",
            "description": f"""La institución aplica el instrumento “Pauta de evaluación de servicios digitales” para evaluar la calidad web del servicio digital más demandado "{service_name}" en base a un conjunto de estándares de calidad promovidos por Gobierno Digital, organizados en dimensiones e indicadores."""
        },

        "Gestión de Datos": {
            "dimension_name": "Gestión de Datos",
            "instrument_label": "gestion_datos",
            "description": "La institución aplica el instrumento “Marco de Referencia de Gestión de Datos del Estado” para evaluar las capacidades institucionales para hacer un uso estratégico de los datos, en base a un conjunto de estándares de gestión de datos promovidos por Gobierno Digital, organizados en 12 dimensiones."
        }
    }
    return DIMENSIONS


def get_milestones_by_year(oae_id):
    try:
        years = [str(datetime.now().year + i) for i in range(8)]  
        full_data = f_prioritized_subdimensions(oae_id)
        final_payload = {} 
        for year in years:
            year_str = str(year)
            year_data = []
            for dim in full_data:
                sub_list = []
                for sub in dim.get("subdimensions", []):
                    init_list = []
                    for ini in sub.get("initiatives", []):
                        ms = [m for m in ini.get("milestones", []) if year_str in str(m.get("end_date", ""))]
                        impl_list = ini.get("completed_implements")
                        impl_record = next(
                            (item for item in impl_list if str(item.get("anio")) == year_str), 
                            None
                        )
                        current_completed_val = impl_record.get("completed_implement") if impl_record else None
                        if ms:
                            init_list.append({**ini, "milestones": ms, "completed_implement": current_completed_val})
                    if init_list:
                        sub_list.append({**sub, "initiatives": init_list})
                if sub_list:
                    year_data.append({**dim, "subdimensions": sub_list})
            if year_data:
                final_payload[year_str] = year_data
        return final_payload, 200
    except Exception as e:
        logging.error(f"Error: {str(e)}")
        return final_payload, 500



def f_implement_status(activity_id):
    try:
        result = db.session.execute(text("SELECT * FROM plan.f_implement_status(:_activity_id)"),
                {"_activity_id": activity_id})
        row = result.fetchone()
        if not row or row[0] == 500:
            logging.error(f"Error executing function plan.f_implement_status")
        db.session.commit()
    except Exception as e:
        logging.error(f"Error executing function plan.f_implement_status: {str(e)}")


def process_and_upload_to_s3(oae_id, file, filename):
    if file and file.filename == '':
        return None, {"message": "Nombre de archivo vacío", "status": 422}
    suffix = Path(file.filename).suffix
    if suffix != '.pdf':
        return None, {"message": "Sólo se permiten archivos con extensión .pdf", "status": 500}
    try:
        codigo_oae = db.session.query(OaeModel.codigo).filter_by(id=oae_id).scalar()
        new_uuid   = uuid.uuid4()
        generated_filename = f"{codigo_oae.replace('-', '')}_{filename}_{str(new_uuid).split('-')[-1]}{suffix}"
        pathname    = f"{os.environ.get('AWS_FORM_DIRECTORY')}/{generated_filename}"
        filemanager = filemanagers3()
        upload_success = filemanager.upload_file(file, pathname)
        if not upload_success or not filemanager.file_exists(pathname):
            logging.error(f"Error: {str(e)}")
            return None, {"message": "Internal Server Error", "status": 500}
        return generated_filename, None
    except Exception as e:
        logging.error(f"Error: {str(e)}")
        return None, {"message": "Internal Server Error", "status": 500}


def has_other_active_milestones(oae_id, milestone_id):
    milestones_data, status_code = get_milestones_by_year(oae_id)
    if milestones_data and status_code == 200:
        all_milestones = [
            m for year in milestones_data
            for dim in milestones_data[year]
            for sub in dim.get("subdimensions", [])
            for ini in sub.get("initiatives", [])
            for m in ini.get("milestones", [])
        ]
        active_ids = [
            str(m.get("milestone_id")) for m in all_milestones
            if not m.get("postponed")
        ]
        if len(active_ids) > 1:
            return True
        if len(active_ids) == 1 and active_ids[0]!= str(milestone_id):
            return True
        return False


def f_update_implementation_status(initiative_oae_id, year):
    query = db.session.execute(
        text("SELECT * FROM plan.f_update_implementation_status(:initiative_oae_id, :year)"), 
            {"initiative_oae_id": initiative_oae_id, "year": int(year)}
    )
    status = query.fetchone()[0]
    if 'error' in status: logging.error(f"Error in-> f_update_implementation_status")
    db.session.commit()


def send_notification(oae_id, notification):
    if notification['period_state_id'] == 3:
        try:
            base_url = os.getenv("USER_URL", "http://localhost:8003/user/")
            url      = f"{base_url}entity/automatic_notifications/send"
            requests.post(url, json=notification)
            return notification
        except requests.RequestException as e:
            logging.error(f"Error sending notification: {str(e)}")
            return None


def current_time():
    return datetime.now(pytz.timezone('Chile/Continental')).strftime('%Y-%m-%d %H:%M:%S')


def execute_stage_action(oae_id, period_id, data, period_state, now):
    try:
        from reports.generate_otf import OTF
        otf = OTF()
        for stage in data:
            if not stage.get('completed'):
                continue
            if stage.get('period_oae_state_id') == 3:   
                code = stage.get('code')
                notification = notification_by_stage_type(oae_id, code, period_state, now)
                if stage.get('otf'): 
                    file_data = otf._render_and_upload_otf(oae_id, notification, code)
                    if file_data: notification['otf'] = file_data
                send_notification(oae_id, notification)
            '''else:
                logging.error(f"No existe la institución asociada al periodo o period_state_id es distinto a 1.")
                return False'''
        return True
    except Exception as e:
        logging.error(f"Error: {str(e)}")
        return False


def get_stage3_summary(oae_id):
    try:
        query = db.session.execute(
            text("SELECT * FROM plan.f_general_plan_progress(:anio, :oae_id)"),{"anio": int(current_time()[:4]) ,"oae_id": oae_id})
        res = query.fetchone()[0]
        if 'error' in res:  
            return None
        return res
    except Exception as e:
        logging.error(f"Error in plan.f_general_plan_progress:{str(e)}")
        return None

def extract_header_credentials():
    oae_id  = request.headers.get('X-OAE-ID')  
    user_id = request.headers.get('X-USER-ID')
    return oae_id, user_id