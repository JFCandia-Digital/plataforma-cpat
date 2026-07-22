import pytz
from uuid import UUID
from flask import request, jsonify, make_response
from flask.views import MethodView
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from sqlalchemy.orm import joinedload, noload
from marshmallow import ValidationError
from check_permission import check_permission
from flask_smorest import Blueprint, abort
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum
from config.db import db
from dto import FormSchema, ItemSchema, QuestionSchema, SectionSchema
from models import (
    FormModel,
    SectionModel,
    QuestionModel,
    ItemModel,
    FormStateEnum,
    ItemsQuestionsModel,
    ResponsesModel,
    InitiativeModel,
    OaeSubgroupModel,
    FormOaeWeighingModel,
    FormSubgroupModel,
    PeriodModel,
    ResponsesModel
)
from helpers.utils import unbound, current_time
from psycopg2 import errorcodes
import logging
from sqlalchemy import text, null
from helpers.utils import valid_period_admin, get_form_oae
from sqlalchemy.sql import func
import pandas as pd
import io, json
from datetime import datetime
from reports.generate_form import FormPdfCollection

blp = Blueprint("Form", __name__, description="Form")

@blp.route("/entity/form/oae")
class FormCollection(MethodView):
    @check_permission(ResourceEnum.FORM, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, FormSchema(many=True))
    def get(self):
        oae_id = request.headers.get('x-oae-id')
        if oae_id:
            try:
                query = (
                    db.session.query(FormModel, InitiativeModel, FormOaeWeighingModel)
                    .join(FormSubgroupModel, FormModel.id == FormSubgroupModel.form_id)
                    .join(OaeSubgroupModel, FormSubgroupModel.subgroup_id == OaeSubgroupModel.subgroup_id)
                    .join(InitiativeModel, FormModel.initiative_id == InitiativeModel.id)
                    .join(FormOaeWeighingModel,
                          (FormModel.id == FormOaeWeighingModel.form_id) &
                          (FormOaeWeighingModel.oae_id == oae_id),
                          isouter=True)
                    .filter(OaeSubgroupModel.oae_id == oae_id)
                    .options(joinedload(FormModel.initiative))
                    #.order_by(FormModel.sequence.isnot(None), FormModel.sequence.asc())
                    .order_by(FormModel.sequence.asc().nulls_last())
                    .all()
                )
                forms = []
                for form, initiative, weighing in query:
                    form_data = {
                        "id": form.id,
                        "name": form.name,
                        "description": form.description,
                        "initiative": {
                            "id": initiative.id,
                            "name": initiative.name,
                            "clase": initiative.clase
                        },
                        "active": form.active,
                        "threshold_1": form.threshold_1,
                        "threshold_2": form.threshold_2,
                        "form_oae_weighing": {
                            "id": weighing.id if weighing else None,
                            "weighing": weighing.weighing if weighing else None,
                            "state": weighing.state if weighing else None,
                            "active": weighing.active if weighing else None,
                        }
                    }
                    forms.append(form_data)
                return jsonify(forms), 200
            except Exception as e:
                return jsonify({"error": "Internal server error"}), 500
        else: return jsonify({"message": "OAE does not exist."})



@blp.route("/entity/form")
class FormCollection(MethodView):
    @check_permission(ResourceEnum.FORM, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, FormSchema(many=True))
    def get(self):
        """ List Forms """
        forms = FormModel.query.all()
        return forms

    @check_permission(ResourceEnum.FORM, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.CREATE}', request)
    @blp.arguments(FormSchema)
    @blp.response(200, FormSchema)
    def post(self, args):
        """ CREATE Form"""
        try:
            periodo = valid_period_admin()
            if periodo > 0:
                return jsonify({"message": "No es posible crear formulario si hay un periodo abierto."}), 422
            elif periodo == -1:
                return jsonify({"message": "Ocurrio una excepción al validar periodo."}), 500
        
            subgroups = args.pop("subgroup_id", None)
            if subgroups:
                sequence_max = db.session.query(func.max(FormModel.sequence)).scalar()
                sequence_max = 0 if sequence_max is None else sequence_max + 1
                args["sequence"] = sequence_max
                form = FormModel(**args)
                db.session.add(form)
                db.session.flush()
                for item in subgroups:
                    form_subgroup = FormSubgroupModel(**{"form_id": form.id, "subgroup_id": item})
                    db.session.add(form_subgroup)
                db.session.commit()
                return jsonify(form.id)
            else:
                return jsonify({"message": "No se encontraron los subgrupos"}), 422
        except SQLAlchemyError as e:
            return jsonify({"message": "An error occurred while creating form."}), 500


@blp.route("/entity/form/<string:form_id>")
class FormCollection(MethodView):
    # @check_permission(ResourceEnum.FORM, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ONE}', request)
    @blp.response(200)
    def get(self, form_id):
        form_instance = db.session.query(FormModel).options(
            joinedload(FormModel.section).joinedload(SectionModel.question).options(noload(QuestionModel.responses))
        ).filter(FormModel.id == form_id).one_or_none()

        if not form_instance:
            return jsonify({"message": "No se encontraron formularios"}), 404

        schema = FormSchema()
        form_data = schema.dump(form_instance)

        form_data["section"] = [
            section for section in form_data["section"]
            if section["deleted_at"] is None
        ]

        for section in form_data["section"]:
            section["question"] = [
                question for question in section["question"]
                if question["deleted_at"] is None
            ]
        return form_data, 200


    # @check_permission(ResourceEnum.FORM, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.UPDATE}', request)
    @blp.arguments(FormSchema)
    @blp.response(200, FormSchema)
    def put(self, form_data, form_id):
        try:
            periodo = valid_period_admin()
            if periodo > 0:
                return jsonify({"message": "No es posible editar formulario si hay un periodo abierto."}), 422
            elif periodo == -1:
                return jsonify({"message": "Ocurrio una excepción al validar periodo."}), 500

            with db.session().no_autoflush as session:
                form_instance = FormModel.query.get_or_404(form_id)
                if form_instance:
                    form_instance.name = form_data["name"]
                    form_instance.description = form_data["description"]
                    form_instance.initiative_id = form_data["initiative_id"]
                    form_instance.threshold_1 = form_data.get("threshold_1")
                    form_instance.threshold_2 = form_data.get("threshold_2")

                editar_detalle = form_data.get("editar_detalle")

                if editar_detalle:
                    subgroup = form_data.get("subgroup_id", False)
                    form_subgroup_instance = FormSubgroupModel.query.filter(FormSubgroupModel.form_id==form_id).all()
                    for item_fs in form_subgroup_instance:
                        db.session.delete(item_fs)

                    for item_form_subgroup in subgroup:
                        form_subgroup = FormSubgroupModel(**{"form_id": form_id, "subgroup_id": item_form_subgroup})
                        db.session.add(form_subgroup)

                #if "section" in form_data:
                if not editar_detalle:
                    #sections = form_data["section"]
                    sections = form_data.get("section", None)
                    questions_weighing = 0
                    sections_list = []
                    for section_item in sections:
                        questions = section_item.pop("question", [])
                        for question_item in questions:
                            question_item.pop('text_response', None)
                            #question_item.pop('status', None)
                        if section_item.get("id"):
                            section_instance = session.query(SectionModel).get(
                                str(section_item.get("id")))
                            if section_instance:
                                for key, value in section_item.items():
                                    setattr(section_instance, key, value)
                            else:
                                section_instance = SectionModel(
                                    form_id=form_instance.id, **section_item)
                            session.flush()
                        if len(questions) > 0:
                            question_list = []
                            for question_item in questions:
                                items = question_item.pop("item", [])
                                valid_question = QuestionSchema().load(
                                    question_item)
                                if question_item.get("id"):
                                    question_instance = QuestionModel.query.get(
                                        question_item.get("id"))
                                    if question_instance:
                                        for key, value in valid_question.items():
                                            setattr(question_instance, key, value)
                                    else:
                                        question_instance = QuestionModel(
                                            section_id=section_instance.id, 
                                            **valid_question)
                                if items:
                                    items_list = []
                                    for item in items:
                                        valid_item = ItemSchema().load(item)
                                        if item.get("id"):
                                            item_created = ItemModel.query.get(
                                                item.get("id"))
                                            if item_created:
                                                for key, value in valid_item.items():
                                                    setattr(item_created, key, value)
                                                items_list.append(item_created)
                                        else:
                                            items_list.append(
                                                ItemModel(**valid_item))
                                    question_instance.item = items_list
                                question_list.append(question_instance)
                                questions_weighing += valid_question["weighing"]
                            section_instance.question = question_list
                        sections_list.append(section_instance)
                    form_instance.section = sections_list
                    if questions_weighing != 100:
                        raise ValidationError("La suma de las ponderaciones de cada pregunta debe sumar 100.")
                session.commit()
                return form_instance
        except ValidationError as e:
            return jsonify({"message": e.messages}), 400
        except IntegrityError as e:
            return jsonify({"message": "Error en la integridad de la base de datos"}), 400
        except SQLAlchemyError as e:
            print (e)
            return jsonify(
                {"message": "An error occurred while inserting the item."}), 500
        except Exception as e:
            print (e)
            return jsonify(
                {"message": "Error no controlado"}), 500

    @check_permission(ResourceEnum.FORM, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.DELETE}', request)
    def delete(self, form_id):
        periodo = valid_period_admin()
        if periodo > 0:
            return jsonify({"message": "No es posible editar formulario si hay un periodo abierto."}), 422
        elif periodo == -1:
            return jsonify({"message": "Ocurrio una excepción al validar periodo."}), 500
        
        form_instance = FormModel.query.get_or_404(form_id)
        deleted_sections_id = unbound(SectionModel, form_instance, "form_id")
        for section_id in deleted_sections_id:
            deleted_questions_id = unbound(QuestionModel, None, "section_id", section_id)
            for question_id in deleted_questions_id:
                unbound(ItemsQuestionsModel, None, "question_id", question_id)
        form_instance.initiative_id = None
        form_instance.delete()
        db.session.commit()
        return {"message": "Form Deleted"}, 200


@blp.route("/entity/form/<string:form_id>/declarar")
class FormCollection(MethodView):
    #@check_permission(ResourceEnum.FORM, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ONE}', request)
    @blp.response(200, FormSchema)
    def get(self, form_id):
        try:
            oae_id = request.headers.get('X-OAE-ID')
            return get_form_oae(oae_id=oae_id,form_id=form_id)
        except Exception as e:
            return jsonify({"message": "Error al obtener el formulario"}), 404

@blp.route("/entity/form/<string:oae_id>/<string:form_id>/declarar")
class FormCollection(MethodView):
    #@check_permission(ResourceEnum.FORM, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ONE}', request)
    @blp.response(200, FormSchema)
    def get(self, oae_id, form_id):
        try:
            rol_name = request.headers.get('x-rol-name')
            if rol_name not in ["super_admin","admin_agenda","invitado_general","invitado_ministerial"]:
                return jsonify({"message": "Acceso denegado"}), 403
            else:
                return get_form_oae(oae_id=oae_id,form_id=form_id)
        except Exception as e:
            return jsonify({"message": "Error al obtener el formulario"}), 404

@blp.route("/entity/form/close/<string:form_id>/")
class FormCollection(MethodView):
    @check_permission(ResourceEnum.FORM, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.UPDATE}', request)
    @blp.response(200, FormSchema)
    def patch(self, form_id):
        try:
            form_instance = FormModel.query.get_or_404(form_id)
            # !TODO needs more validation
            if form_instance.live_state == FormStateEnum.EN_PROCESO.value:
                form_instance.state = FormStateEnum.COMPLETADO
            else:
                return jsonify({"message": "Form not valid to be closed"}), 400

            db.session.commit()
            return form_instance
        except ValidationError as e:
            return jsonify({"message": e.messages}), 400
        except IntegrityError as e:
            return jsonify({"message": "Error en la integridad de la base de datos"}), 400
        except SQLAlchemyError as e:
            return jsonify(
                {"message": "An error occurred while inserting the item."}), 500


@blp.route("/entity/form/open-period")
class FormCollection(MethodView):
    @check_permission(ResourceEnum.FORM, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, FormSchema(many=True))
    def get(self):
        """ List Forms with open periods"""
        now = datetime.datetime.now()
        valid_forms = []
        forms = FormModel.query.all()
        for form in forms:
            if form.initiative.periods:
                if form.initiative.periods[0].start < now <= form.initiative.periods[0].end:
                    valid_forms.append(form)
        return valid_forms

@blp.route("/entity/form/<string:form_id>/umbrales")
class FormCollection(MethodView):

    # @check_permission(ResourceEnum.FORM, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ONE}', request)
    @blp.response(200, FormSchema)
    def patch(self, form_id):
        try:
            periodo = valid_period_admin()
            if periodo > 0:
                return jsonify({"message": "No es posible editar formulario si hay un periodo abierto."}), 422
            elif periodo == -1:
                return jsonify({"message": "Ocurrio una excepción al validar periodo."}), 500

            form_data = request.json
            form_instance = FormModel.query.filter(FormModel.id==form_id).one_or_none()
            if form_instance:
                form_instance.threshold_1 = form_data.get("threshold_1")
                form_instance.threshold_2 = form_data.get("threshold_2")
            else:
                return jsonify({"message": "Formulario no encontrado"}), 404
            db.session.commit()
            return form_instance, 200
        except Exception as e:
            logging.error(f"Error - {e}")
            return jsonify({"message": "Ocurrió una excepción modificar umbral"}), 500


@blp.route("/entity/form/<string:form_id>/section")
class FormCollection(MethodView):
    # @check_permission(ResourceEnum.FORM, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ONE}', request)
    @blp.response(200, SectionSchema)
    def post(self, form_id=None):
        try:
            periodo = valid_period_admin()
            if periodo > 0:
                return jsonify({"message": "No es posible editar formulario si hay un periodo abierto."}), 422
            elif periodo == -1:
                return jsonify({"message": "Ocurrio una excepción al validar periodo."}), 500

            data_section = request.json
            form_instance = FormModel.query.filter(FormModel.id == form_id).one_or_none()
            if form_instance:
                data_section["form_id"] = form_id
                section_instance = SectionModel(**data_section)
                db.session.add(section_instance)
            else:
                return jsonify({"message": "Formulario no encontrado"}), 404
            db.session.commit()
            return section_instance, 200
        except Exception as e:
            logging.error(f"Error - {e}")
            return jsonify({"message": "Ocurrió una excepción al crear la sección"}), 500


@blp.route("/entity/form/section/<string:section_id>")
class FormCollection(MethodView):
    # @check_permission(ResourceEnum.FORM, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ONE}', request)
    @blp.response(200, SectionSchema)
    def put(self, section_id):
        try:
            periodo = valid_period_admin()
            if periodo > 0:
                return jsonify({"message": "No es posible editar formulario si hay un periodo abierto."}), 422
            elif periodo == -1:
                return jsonify({"message": "Ocurrio una excepción al validar periodo."}), 500

            data_section = request.json
            section_instance = SectionModel.query.filter(SectionModel.id==section_id).one_or_none()
            if section_instance:
                section_instance.name = data_section["name"]
                section_instance.description = data_section["description"]
                section_instance.sequence = data_section["sequence"]
            else:
                return jsonify({"message": "Sección no encontrada"}), 404
            db.session.commit()
            return section_instance, 200
        except Exception as e:
            logging.error(f"Error - {e}")
            return jsonify({"message": "Ocurrió una excepción al modificar la sección"}), 500

    #@blp.response(200)
    def delete(self, section_id):
        try:
            periodo = valid_period_admin()
            if periodo > 0:
                return jsonify({"message": "No es posible editar formulario si hay un periodo abierto."}), 422
            elif periodo == -1:
                return jsonify({"message": "Ocurrio una excepción al validar periodo."}), 500

            form = request.json
            form_id = form.get("form_id")
            section_instance = SectionModel.query.filter(SectionModel.id==section_id).one_or_none()
            if section_instance:
                for question_item in section_instance.question:
                    for item in question_item.item:
                        iq_instance = ItemsQuestionsModel.query.filter(ItemsQuestionsModel.item_id==item.id,
                            ItemsQuestionsModel.question_id==question_item.id).all()
                        for item_iq in iq_instance:
                            item_iq.delete()
                        item.delete()
                    question_item.delete()
                section_instance.delete()
            else:
                return jsonify({"message": "Sección no encontrada"}), 404
            db.session.commit()

            db.session.execute(
                text("SELECT * FROM public.f_registry_weighing_questions(:form_id)"), 
                {"form_id": form_id}
            ) 
            db.session.commit()

            return jsonify({"message": "Sección eliminada correctamente"}), 200
        except Exception as e:
            logging.error(f"Error - {e}")
            return jsonify({"message": "Ocurrió una excepción al eliminar la sección"}), 500


@blp.route("/entity/form/section/<string:section_id>/question")
class FormCollection(MethodView):
    @blp.response(200, QuestionSchema(many=True))
    def post(self, section_id):
        """ Crea pregunta"""
        try:
            periodo = valid_period_admin()
            if periodo > 0:
                return jsonify({"message": "No es posible editar formulario si hay un periodo abierto."}), 422
            elif periodo == -1:
                return jsonify({"message": "Ocurrio una excepción al validar periodo."}), 500
            data_question = request.json
            form_id = data_question.pop("form_id", None)
            data_item = data_question.pop("item", None)
            if data_question:
                data_question["section_id"] = section_id
                question_instance = QuestionModel(**data_question)
                items = []
                for item in data_item:
                    item_instance = ItemModel(**item)
                    items.append(item_instance)
                question_instance.item.extend(items)
                db.session.add_all([question_instance]+items)
            else:
                return jsonify({"message": "Item de las preguntas requeridos."}), 422
            db.session.commit()

            percentage = db.session.execute(
                text("SELECT * FROM public.f_registry_weighing_questions(:form_id)"), 
                {"form_id": form_id}
            ) 
            resp = percentage.fetchone()[0]
            db.session.commit()
            return [question_instance], 200
        except Exception as e:
            logging.error(f"Error - {e}")
            return jsonify({"message": "Ocurrió una excepción al crear las preguntas"}), 500


@blp.route("/entity/form/section/question/<string:question_id>")
class FormCollection(MethodView):
    @blp.response(200, QuestionSchema(many=True))
    def put(self, question_id):
        """ Edita pregunta"""
        try:
            periodo = valid_period_admin()
            if periodo > 0:
                return jsonify({"message": "No es posible editar formulario si hay un periodo abierto."}), 422
            elif periodo == -1:
                return jsonify({"message": "Ocurrio una excepción al validar periodo."}), 500
            data_question = request.json
            form_id = data_question.get("form_id")
            data_item = data_question.pop("item", None)
            if data_question:
                question_instance = QuestionModel.query.filter(QuestionModel.id==question_id).one_or_none()
                if question_instance:
                    question_instance.text = data_question["text"]
                    question_instance.uploap_template = data_question.get("uploap_template", "")
                    question_instance.type = data_question["type"]
                    #question_instance.text_response = data_question["text_response"]
                    question_instance.weighing = data_question["weighing"]
                    # question_instance.label = data_question["label"]
                    question_instance.description = data_question["description"]
                    question_instance.read_only = data_question["read_only"]
                    question_instance.optional = data_question["optional"]
                    question_instance.extension_file = data_question["extension_file"]
                    items = []
                    for item in data_item:
                        if item.get("id", None):
                            iq_instance = ItemModel.query.filter(ItemModel.id==item["id"]).one_or_none()
                            iq_instance.label = item["label"]
                            iq_instance.value = item["value"]
                            items.append(iq_instance)
                        else:
                            #item.pop("id", None)
                            iq_instance = ItemModel(**item)
                            items.append(iq_instance)
                            # iq_instance = ItemsQuestionsModel(**item)
                            # items.append(iq_instance)
                    question_instance.item.extend(items)
                    db.session.add(question_instance)
                    db.session.commit()

                    db.session.execute(
                        text("SELECT * FROM public.f_registry_weighing_questions(:form_id)"), 
                        {"form_id": form_id}
                    )
                    db.session.commit()
                    question = QuestionModel.query.filter(QuestionModel.id == question_id).one_or_none()
                    return [question], 200
                else:
                    return jsonify({"message": "Pregunta no encontrada"}), 404
            else:
                return jsonify({"message": "Pregunta no tiene información requerida"}), 422
        except Exception as e:
            logging.error(f"Error - {e}")
            return jsonify({"message": "Ocurrió una excepción al actualizar las preguntas"}), 500


    def delete(self, question_id):
        try:
            periodo = valid_period_admin()
            if periodo > 0:
                return jsonify({"message": "No es posible editar formulario si hay un periodo abierto."}), 422
            elif periodo == -1:
                return jsonify({"message": "Ocurrio una excepción al validar periodo."}), 500

            form = request.json
            form_id = form.get("form_id")
            question_instance = QuestionModel.query.filter(QuestionModel.id == question_id).all()
            if question_instance:
                for question_item in question_instance:
                    for item in question_item.item:
                        iq_instance = ItemsQuestionsModel.query.filter(ItemsQuestionsModel.item_id==item.id,
                            ItemsQuestionsModel.question_id==question_item.id).all()
                        for item_iq in iq_instance:
                            item_iq.delete()
                        item.delete()
                    question_item.delete()
            else:
                return jsonify({"message": "Pregunta no encontrada"}), 404

            db.session.commit()

            db.session.execute(
                text("SELECT * FROM public.f_registry_weighing_questions(:form_id)"), 
                {"form_id": form_id}
            ) 
            db.session.commit()

            return jsonify({"message": "Pregunta eliminada correctamente"}), 200
        except Exception as e:
            logging.error(f"Error - {e}")
            return jsonify({"message": "Pregunta una excepción al eliminar la pregunta"}), 500


@blp.route("/entity/form/details/oae/<string:oae_id>/<int:stage>")
class FormCollection(MethodView):
    @check_permission(ResourceEnum.FORM, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, FormSchema(many=True))
    def get(self, oae_id, stage):
        try:
            logging.info(f"Form Details OAE_ID: {oae_id}")
            query  = """SELECT * FROM public.f_form_details(:_now, :_stage, :_oae_id)"""
            result = db.session.execute( text(query), {"_now": current_time(), "_stage": stage, "_oae_id": oae_id} )
            rows   = result.fetchall()
            column_names = result.keys()
            rows_serializable = [{col_name: value for col_name, value in zip(column_names, row)} for row in rows]
            return jsonify(rows_serializable), 200
        except Exception as e:
            logging.error(f"Error form/details/oae - {e}")
            return jsonify({"message": "Internal Server Error"}), 500



@blp.route("/entity/form/download-form/<string:oae_id>")
class FormCollection(MethodView):
    @check_permission(ResourceEnum.QUESTION, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.REPORT_DOWNLOAD}', request)
    def get(self, oae_id):
        try:
            forms = (
                db.session.query(FormModel)
                .join(FormOaeWeighingModel, FormModel.id == FormOaeWeighingModel.form_id)
                .filter(FormOaeWeighingModel.oae_id == oae_id, FormModel.deleted_at.is_(None))
                .order_by(FormModel.sequence.asc())
                .all()
            )

            if not forms:
                return {"error": f"No se encontraron formularios para la OAE: {oae_id}"}, 404

            output = io.BytesIO()
            with pd.ExcelWriter(output, engine="openpyxl") as writer:
                for form in forms:
                    rows = []
                    sections = db.session.query(SectionModel).filter(SectionModel.form_id == form.id).all()
                    if not sections:
                        rows.append({"Sección": "", "Pregunta": "", "Descripción": "", "Respuesta": ""})
                    else:
                        for section in sections:
                            questions = db.session.query(QuestionModel).filter(QuestionModel.section_id == section.id).all()
                            for q in questions:
                                response_record = (
                                    db.session.query(ResponsesModel, ResponsesModel.__table__.c.metadata.label("response_metadata"))
                                    .filter(ResponsesModel.question_id == q.id).first()
                                )
                                response = ""
                                if response_record:
                                    metadata_value = response_record.response_metadata
                                    if metadata_value:
                                        if q.type == "Numeric":
                                            numerator   = metadata_value.get("numerator_response") or "No Ingresado"
                                            denominator = metadata_value.get("denominator_response") or "No Ingresado"
                                            response = f"{numerator}/{denominator}"
                                        else:
                                            response = metadata_value.get("text_response")

                                rows.append({
                                    "Pregunta": q.text,
                                    "Sección": section.name,
                                    "Descripción": q.description,
                                    "Respuesta": response
                                })
                    df = pd.DataFrame(rows, columns=["Sección", "Pregunta", "Descripción", "Respuesta"])
                    df.to_excel(writer, sheet_name=form.name, index=False)

            output.seek(0)
            response = make_response(output.read())
            response.headers["Content-Disposition"] = "attachment; filename=formularios.xlsx"
            response.headers["Content-type"] = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            return response
        except Exception as e:
            logging.error(f"An error occurred while generating or downloading the forms: {str(e)}")
            return jsonify({"error": f"Internal Server Error"}), 500



@blp.route("/entity/form/generate-pdf/<string:form_id>")
class FormCollection(MethodView):
    def get(self, form_id):
        try:
            oae_id   = request.headers.get('X-OAE-ID')
            data     = get_form_oae(oae_id, form_id)

            db_update = db.session.query(FormOaeWeighingModel.update_at).filter(
                FormOaeWeighingModel.form_id == form_id,
                FormOaeWeighingModel.oae_id == oae_id
            ).scalar()

            update_at = db_update.strftime('%Y-%m-%d %H:%M') if db_update else 'No se han registrado cambios.'

            form_pdf = FormPdfCollection().generatePdf(data, form_id, update_at)
            if form_pdf: return form_pdf, 200
            else: return jsonify({"message": "Error al generar Pdf."}), 500
        except Exception as e:
            logging.error(f"Error: {e}")
            return jsonify({"message": "Error al generar Pdf."}), 500