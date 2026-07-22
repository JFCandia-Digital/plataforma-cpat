from flask import request, jsonify
from flask.views import MethodView
from sqlalchemy.exc import SQLAlchemyError
from check_permission import check_permission
from flask_smorest import Blueprint, abort
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum
from config.db import db
from dto import PhaseSchema
from models import (
    PhaseModel,
    AxisModel,
    AxisPhase,
    InitiativeModel,
    FormSubgroupModel,
    FormOaeWeighingModel,
    FormModel,
    SectionModel,
    QuestionModel,
    ItemsQuestionsModel
)
from helpers.utils import unbound


blp = Blueprint("Phase", __name__, description="Phase")


@blp.route("/entity/phase")
class PhaseCollection(MethodView):

    @check_permission(ResourceEnum.PHASE, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, PhaseSchema(many=True))
    def get(self):
        """ List Phase """
        phase = PhaseModel.query.all()
        return phase

    @check_permission(ResourceEnum.PHASE, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.CREATE}', request)
    @blp.arguments(PhaseSchema)
    @blp.response(201)
    def post(self, args):
        """ CREATE Phase """
        axis_list = args.pop("axis")
        phase = PhaseModel(**args)
        if axis_list:
            axes_instance = AxisModel.query.filter(
                AxisModel.id.in_(axis_list)
            ).all()
            phase.axis.extend(axes_instance)
        db.session.add(phase)
        db.session.commit()
        return jsonify(phase.id)


@blp.route("/entity/phase/<string:phase_id>")
class PhaseCollection(MethodView):
    @check_permission(ResourceEnum.PHASE, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ONE}', request)
    @blp.response(200, PhaseSchema)
    def get(self, phase_id):
        phase_instance = PhaseModel.query.get_or_404(phase_id)
        return phase_instance

    @check_permission(ResourceEnum.PHASE, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.UPDATE}', request)
    @blp.arguments(PhaseSchema)
    @blp.response(200, PhaseSchema)
    def put(self, item_data, phase_id):
        try:
            item = PhaseModel.query.get_or_404(phase_id)
            axis_to_unbound = AxisPhase.query.filter(
                AxisPhase.phase_id == item.id
            ).all()
            for axis in axis_to_unbound:
                axis.delete()

            if "axis" in item_data:
                axes_instance = AxisModel.query.filter(
                    AxisModel.id.in_(item_data["axis"])
                ).all()
                item.axis = axes_instance
            else:
                item.axis = []
            db.session.commit()
            return item
        except SQLAlchemyError:
            abort(500, message="An error occurred while inserting the item.")


    @check_permission(ResourceEnum.PHASE, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.DELETE}', request)
    def delete(self, phase_id):
        try:
            phase_instance = PhaseModel.query.get_or_404(phase_id)
            initiative_id = phase_instance.initiative_id
            if initiative_id:
                initiative_instance = InitiativeModel.query.get_or_404(phase_instance.initiative_id)
                deleted_forms_id = unbound(FormModel, initiative_instance, "initiative_id")
                for form_id in deleted_forms_id:
                    unbound(FormSubgroupModel, None, "form_id", form_id)
                    unbound(FormOaeWeighingModel, None, "form_id", form_id)
                    deleted_sections_id = unbound(SectionModel, None, "form_id", form_id)
                    for section_id in deleted_sections_id:
                        deleted_questions_id = unbound(QuestionModel, None, "section_id", section_id)
                        for question_id in deleted_questions_id:
                            unbound(ItemsQuestionsModel, None, "question_id", question_id)
                initiative_instance.delete()
            unbound(AxisPhase, phase_instance, "phase_id")
            phase_instance.delete()
            db.session.commit()
            return jsonify({"message": "Phase deleted"}), 200
        except SQLAlchemyError as e:
            abort(500, message="An error occurred while deleting the phase.")
