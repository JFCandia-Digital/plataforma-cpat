import logging
import uuid
from pathlib import Path
from flask import request, jsonify
from flask.views import MethodView
from sqlalchemy.exc import SQLAlchemyError
from check_permission import check_permission
from flask_smorest import Blueprint, abort
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum
from sqlalchemy import text
from config.db import db
from dto import QuestionSchema
from models import QuestionModel, ItemModel, ItemsQuestionsModel, FormModel, ResponsesModel, OaeModel
from helpers.utils import unbound, current_time
from helpers.file_manager_s3 import FileManagerS3 as filemanagers3
from config.audit import registrar_audit, obtener_cabecera
import json
import os, os.path
from datetime import datetime
import pytz
from helpers.utils import f_period_state, insert_answers_to_db, get_user_full_name

blp = Blueprint("Question", __name__, description="Question")


@blp.route("/entity/question")
class QuestionCollection(MethodView):

    @check_permission(ResourceEnum.QUESTION, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, QuestionSchema(many=True))
    def get(self):
        questions = QuestionModel.query.all()
        return questions
    
    @check_permission(ResourceEnum.QUESTION, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.CREATE}', request)
    @blp.arguments(QuestionSchema)
    @blp.response(200, QuestionSchema)
    def post(self, args):
        question = QuestionModel(**args)
        db.session.add(question)
        db.session.commit()
        return question
    

@blp.route("/entity/question/<string:question_id>")
class QuestionsCollection(MethodView):

    @check_permission(ResourceEnum.QUESTION, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ONE}', request)
    @blp.response(200, QuestionSchema)
    def get(self, question_id):
        question_instance = QuestionModel.query.get_or_404(question_id)
        return question_instance


    @check_permission(ResourceEnum.QUESTION, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.UPDATE}', request)
    @blp.arguments(QuestionSchema)
    @blp.response(200, QuestionSchema)
    def put(self, body, question_id):
        try:
            question_instance = QuestionModel.query.get_or_404(question_id)
            question_instance.text = body["text"]
            question_instance.description = body["description"]
            question_instance.type = body.get("type", "")
            #question_instance.text_response = body.get("text_response", "")
            question_instance.section_id = body.get("section_id")
            question_instance.label = body.get("label", "")
            question_instance.weighing = body.get("weighing", "")
            question_instance.component = body.get("component", "")
            question_instance.type_index = body.get("type_index")
            if "item" in body:
                items_to_unbound = ItemsQuestionsModel.query.filter(
                    ItemsQuestionsModel.question_id==question_instance.id).all()
                for item in items_to_unbound:
                    item.delete()
                item_instace = ItemModel.query.filter(ItemModel.id.in_(body["item"])).all()
                question_instance.item.extend(item_instace)
            db.session.commit()
            return question_instance
        except SQLAlchemyError:
            abort(500, message="An error occurred while inserting the item.")
        

    @check_permission(ResourceEnum.QUESTION, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.DELETE}', request)
    def delete(self, question_id):
        question_instance = QuestionModel.query.get_or_404(question_id)
        unbound(ItemsQuestionsModel, question_instance, "question_id")
        question_instance.delete()
        db.session.commit()
        return jsonify({"message": "Question deleted"}), 200


@blp.route("/entity/question/response")
class QuestionsResponses(MethodView):
    @check_permission(ResourceEnum.QUESTION, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.CREATE}', request)
    @obtener_cabecera
    def patch(self, cabeceras=None):
        try:
            response     = request.json
            oae          = request.headers.get('X-OAE-ID')
            user_id      = request.headers.get('X-USER-ID')
            rol_name     = request.headers.get('X-ROL-NAME')
            users        =  ['super_admin', 'admin_agenda']
            if rol_name not in users:
                periodo      = f_period_state(oae_id=oae,rol_name=rol_name)
                oae_disabled = periodo.get("oae_disabled")
                if oae_disabled == True:
                    return jsonify({"message": "No es posible editar formulario, el período ya no está disponible."}), 422
                elif periodo == -1:
                    return jsonify({"message": "Ocurrio una excepción al validar periodo."}), 500
            form      = response.get("form", [])
            form_id   = form.get("id", None)
            items     = response.get("responses", [])
            user_name = get_user_full_name(user_id)
            resp      = insert_answers_to_db(oae, user_id, user_name, items, form_id, rol_name)
            if response["responses"]:
                cabeceras["affected_record"] = response["form"]["id"]
                cabeceras["section"] = "backoffice/declarar/form"
                cabeceras["meta_data"] = response
                registrar_audit(**cabeceras)
            return (resp)
        except Exception as e:
            logging.error(e)



@blp.route("/entity/question/response/upload-file")
class QuestionsResponsesFile(MethodView):
    @check_permission(ResourceEnum.QUESTION, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.CREATE}', request)
    @obtener_cabecera
    def post(self, cabeceras=None):
        oae          = request.headers.get('X-OAE-ID')
        user_id      = request.headers.get('X-USER-ID')
        rol_name     = request.headers.get('X-ROL-NAME')
        user_name    = get_user_full_name(user_id)
        users        = ['super_admin', 'admin_agenda']
        if rol_name not in users:
            periodo      = f_period_state(oae_id=oae,rol_name=rol_name)
            oae_disabled = periodo.get("oae_disabled")
            if oae_disabled == True:
                return jsonify({"message": "No es posible editar formulario, el período ya no está disponible."}), 422
            elif periodo == -1:
                return jsonify({"message": "Ocurrio una excepción al validar periodo."}), 500
        if 'file' not in request.files:
            return jsonify({'message': 'No se proporcionó ningún archivo','file_name': None, 'response_id': None}), 422
        file = request.files['file']
        if file.filename == '':
            return jsonify({'message': 'Nombre de archivo vacío'}), 422
        form     = json.loads(request.form.get("form", "null"))
        response = json.loads(request.form.get("responses", "null"))
        if not form or not response:
            return jsonify({'message': 'No se proporcionó información de la pregunta o respuesta', 'file_name': None, 'response_id': None}), 422
        oae_object = OaeModel.query.filter(OaeModel.id == oae).one_or_none()
        if not oae_object:
            raise Exception('Oae No Encontrado')
        else:
            prefijo_nombre = oae_object.codigo_dipres if oae_object.codigo_dipres else oae_object.codigo
        try:
            response_id     = uuid.uuid4()
            item_response   = response["items"][0]
            codigo_oae      = db.session.query(OaeModel.codigo).filter_by(id=oae).scalar()
            uploap_template = db.session.query(QuestionModel.uploap_template).filter_by(id= item_response['question_id']).scalar()
            file_name       = f'{codigo_oae.replace("-", "")}_{uploap_template}_{str(response_id).split("-")[-1]}{Path(file.filename).suffix}'
            path_name       = f'{os.environ.get("AWS_FORM_DIRECTORY")}/{file_name}'
            filemanager     = filemanagers3()
            upload_flag     = filemanager.upload_file(file, path_name)
            if upload_flag is False:
                return jsonify({'message': 'Error al subir archivo', 'file_name': None, 'response_id': None}), 500
            if not filemanager.file_exists(path_name):
                return jsonify({'message': 'Error al subir archivo', 'file_name': None, 'response_id': None}), 500
            else:
                for del_ in ["id", "type", "value"]: item_response.pop(del_, None)
                item_response["id"] = str(response_id)
                item_response["oae_id"] = oae
                item_response["meta_data"] = item_response.pop("metadata")
                item_response["meta_data"]["text_response"] = file_name
                response_instance = ResponsesModel(**item_response)
                db.session.add(response_instance)
                db.session.commit()
                other_responses = json.loads(request.form.get("other_responses", "null"))
                if other_responses: insert_answers_to_db(oae, user_id, user_name, other_responses, form["id"])
                db.session.execute(
                    text("SELECT * FROM public.f_registry_percentage(:form_id,:oae_id,:user_id,:user_name,:now,:rol_name)"),
                    {"form_id": form["id"], "oae_id": oae, "user_id": user_id, "user_name": user_name, "now": current_time(), "rol_name": rol_name}
                )
                db.session.commit()
        except Exception as e:
            logging.error(f"Error Uploap File - {e}")
            filemanager.delete_file(path_name)
            return jsonify({'message': 'Error al agregar la respuesta', 'file_name': None, 'response_id': None}), 500
        cabeceras["affected_record"] = form["id"]
        cabeceras["section"]         = "backoffice/declarar/form/upload-file"
        cabeceras["meta_data"]       = {"form": form, "responses": response}
        registrar_audit(**cabeceras)
        return jsonify({'message': 'Archivo subido exitosamente', 'file_name': file_name, 'response_id': response_instance.id}), 200


@blp.route("/entity/question/response/upload-file/<string:response_id>")
class QuestionsResponsesFileManager(MethodView):
    @check_permission(ResourceEnum.QUESTION, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.DELETE}', request)
    @obtener_cabecera
    def delete(self, cabeceras=None, response_id=None):
        response  = request.json
        oae       = request.headers.get('X-OAE-ID')
        user_id   = request.headers.get('X-USER-ID')
        rol_name  = request.headers.get('X-ROL-NAME')
        user_name = get_user_full_name(user_id)
        users     = ['super_admin', 'admin_agenda']
        if rol_name not in users:
            periodo = f_period_state(oae_id=oae,rol_name=rol_name)
            oae_disabled = periodo.get("oae_disabled")
            if oae_disabled == True:
                return jsonify({"message": "No es posible editar formulario, el período ya no está disponible."}), 422
            elif periodo == -1:
                return jsonify({"message": "Ocurrio una excepción al validar periodo."}), 500

        form = response.get("form", None)
        if not form:
            return jsonify({'message': 'No se proporcionó información del formulario para la eliminación'}), 422

        response_object = ResponsesModel.query.filter(ResponsesModel.id == response_id).one_or_none()
        if response_object:
            file_name   = response_object.meta_data["text_response"]
            file_key    = f"{os.environ.get('AWS_FORM_DIRECTORY')}/{file_name}"
            filemanager = filemanagers3()
            filemanager.delete_file(file_key)

            if not filemanager.file_exists(file_key):
                db.session.delete(response_object)
                db.session.commit()
                cabeceras["affected_record"] = form["id"]
                cabeceras["section"] = "backoffice/declarar/form/delete-file"
                cabeceras["meta_data"] = {'response_id': response_id}
                registrar_audit(**cabeceras)
                db.session.execute(
                    text("SELECT * FROM public.f_registry_percentage(:form_id,:oae_id,:user_id,:user_name,:now,:rol_name)"),
                    {"form_id": form["id"], "oae_id": oae, "user_id": user_id, "user_name": user_name, "now": current_time(), "rol_name": rol_name}
                ) 
                db.session.commit()
                return jsonify({'message': 'Archivo eliminado exitosamente'}), 200
            else:
                return jsonify({'message': 'Error al eliminar el archivo'}), 500
        else:
            return jsonify({'message': 'Id no encontrado, no se puede eliminar el archivo'}), 404


    @check_permission(ResourceEnum.QUESTION, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    def get(self, response_id=None):
        response_object = ResponsesModel.query.filter(ResponsesModel.id == response_id).one_or_none()
        if response_object:
            file_name   = response_object.meta_data["text_response"]
            file_key    = f"{os.environ.get('AWS_FORM_DIRECTORY')}/{file_name}"
            filemanager = filemanagers3()
            upload_flag, url = filemanager.presigned_file_url(file_key)

            if upload_flag:
                return jsonify({'message': 'Url prefirmada obtenida exitosamente', 'download_url': url}), 200
            else:
                return jsonify({'message': 'Error al obtener url prefirmada', 'download_url': None}), 500
        else:
            return jsonify({'message': 'Id no encontrado, no se puede generar la url', 'download_url': None}), 404
