from flask import request, jsonify
from flask.views import MethodView
from sqlalchemy.exc import SQLAlchemyError
from check_permission import check_permission
from flask_smorest import Blueprint, abort
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum
from config.db import db
from dto import LawSchema
from models import (
    LawModel,
    AxisModel,
    AxisPhase,
    PhaseModel,
    InitiativeModel,
    FormModel,
    SectionModel,
    QuestionModel,
    ItemsQuestionsModel,
    PeriodModel
)
from helpers.utils import unbound, get_law_full

blp = Blueprint("Law", __name__, description="Law")


@blp.route("/entity/law")
class LawCollection(MethodView):
    @check_permission(ResourceEnum.LAW, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    def get(self):
        return get_law_full()


    @check_permission(ResourceEnum.LAW, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.CREATE}', request)
    @blp.arguments(LawSchema)
    @blp.response(201)
    def post(self, args):
        phase_id_list = args.pop("phase", None)
        law = LawModel(
            name=args["name"],
            description=args["description"],
            users=args["users"]
        )
        if phase_id_list:
            phase = PhaseModel.query.filter(
                PhaseModel.id.in_(phase_id_list)).all()
            law.phase.extend(phase)
        db.session.add(law)
        db.session.commit()
        return jsonify(law.id)


@blp.route("/entity/law/<string:law_id>")
class LawCollection(MethodView):
    @check_permission(ResourceEnum.LAW, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ONE}', request)
    def get(self, law_id):
        law = get_law_full(law_id=str(law_id))
        return law
    
    @check_permission(ResourceEnum.LAW, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.UPDATE}', request)
    @blp.arguments(LawSchema)
    @blp.response(200, LawSchema)
    def put(self, item_data, law_id):
        try:
            item = LawModel.query.get_or_404(law_id)
            if item:
                item.name = item_data["name"]
                item.description = item_data["description"]
                item.users = item_data["users"]
                if "axis" in item_data:
                    axis = AxisModel.query.filter(AxisModel.id.in_(item_data["axis"])).all()
                    item.axis.extend(axis)
                if "phase" in item_data:
                    phase = PhaseModel.query.filter(
                        PhaseModel.id.in_(item_data["phase"])).all()
                    item.phase.extend(phase)
            else:
                return jsonify({"message": "Item not update."}), 400
            db.session.commit()
            return item
        except SQLAlchemyError:
            abort(500, message="An error occurred while inserting the item.")


    @check_permission(ResourceEnum.LAW, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.DELETE}', request)
    def delete(self, law_id):
        law_instance = LawModel.query.get_or_404(law_id)
        try:
            deleted_axis_id = unbound(AxisModel, law_instance, "law_id")
            for axis_id in deleted_axis_id:
                unbound(AxisPhase, None, "axis_id", axis_id)
            deleted_phase_id = unbound(PhaseModel, law_instance, "law_id")
            for phase_id in deleted_phase_id:
                unbound(AxisPhase, None, "phase_id", phase_id)

            deleted_initiative_id = unbound(InitiativeModel, law_instance, "law_id")
            for initiative_id in deleted_initiative_id:
                deleted_forms_id = unbound(FormModel, None, "initiative_id", initiative_id)
                for form_id in deleted_forms_id:
                    deleted_sections_id = unbound(SectionModel, None, "form_id", form_id)
                    for section_id in deleted_sections_id:
                        deleted_questions_id = unbound(QuestionModel, None, "section_id", section_id)
                        for question_id in deleted_questions_id:
                            unbound(ItemsQuestionsModel, None, "question_id", question_id)
            deleted_period_id = unbound(PeriodModel, law_instance, "law_id")
            law_instance.delete()
            db.session.commit()
        except SQLAlchemyError:
            abort(500, message="An error occurred while deleting Law/Agenda.")
        return jsonify({"message": "Law/Agenda deleted"}), 200


@blp.route("/entity/law/initiative/unoccupied")
class InitiativeCollection(MethodView):
    @check_permission(ResourceEnum.LAW, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, LawSchema(many=True))
    def get(self):
        """ List Law with unoccupied initiatives """
        initiative_instances = InitiativeModel.query.filter(
            InitiativeModel.form == None).all()
        law_id_list = [initiative.law_id for initiative in initiative_instances]
        laws_initiative_without_forms = db.session.query(
            LawModel).filter(LawModel.id.in_(law_id_list)).all()
        return laws_initiative_without_forms
