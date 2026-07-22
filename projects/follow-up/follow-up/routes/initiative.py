from flask import request, jsonify
from flask.views import MethodView
from sqlalchemy.exc import SQLAlchemyError
from check_permission import check_permission
from flask_smorest import Blueprint, abort
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum
from config.db import db
from dto import InitiativeSchema
from models import (
    InitiativeModel,
    PhaseModel,
    SectionModel,
    QuestionModel,
    ItemsQuestionsModel,
    FormModel
)
from helpers.utils import unbound


blp = Blueprint("Initiative", __name__, description="Initiative")


@blp.route("/entity/initiative")
class InitiativeCollection(MethodView):
    @check_permission(ResourceEnum.INITIATIVE, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, InitiativeSchema(many=True))
    def get(self):
        """ List Initiative """
        initiative = InitiativeModel.query.all()
        return initiative

    @check_permission(ResourceEnum.INITIATIVE, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.CREATE}', request)
    @blp.arguments(InitiativeSchema)
    @blp.response(201)
    def post(self, args):
        """ CREATE Initiative """
        phase_id = args.pop("phase", None)
        axis_id = args.get("axis_id", None)
        args["axis_id"] = None if axis_id == '' else axis_id
        initiative = InitiativeModel(**args)
        if phase_id:
            phase = PhaseModel.query.get_or_404(phase_id)
            initiative.phase = phase
        db.session.add(initiative)
        db.session.commit()
        return jsonify(initiative.id)


@blp.route("/entity/initiative/<string:initiative_id>")
class InitiativeCollection(MethodView):
    @check_permission(ResourceEnum.INITIATIVE, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ONE}', request)
    @blp.response(200, InitiativeSchema)
    def get(self, initiative_id):
        initiative_instance = InitiativeModel.query.get_or_404(initiative_id)
        return initiative_instance

    @check_permission(ResourceEnum.INITIATIVE, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.UPDATE}', request)
    @blp.arguments(InitiativeSchema)
    @blp.response(200, InitiativeSchema)
    def put(self, item_data, initiative_id):
        try:
            item = InitiativeModel.query.get_or_404(initiative_id)
            if item:
                item.name = item_data["name"]
                item.description = item_data["description"]
                #item.type = item_data["type"]
                item.law_id = item_data["law_id"]
                axis_id  = item_data["axis_id"] if 'axis_id' in item_data else None
                phase_id = item_data["phase"] if 'phase' in item_data else None
                item.axis_id = axis_id if axis_id else None
                if phase_id:
                    item.phase = PhaseModel.query.get_or_404(phase_id)
                else:
                    item.phase = None
            else:
                return jsonify({"message": "Item not update."}), 400
            db.session.commit()
            return item
        except SQLAlchemyError as e:
            abort(500, message="An error occurred while inserting the item.")


    @check_permission(ResourceEnum.INITIATIVE, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.DELETE}', request)
    def delete(self, initiative_id):
        initiative_instance = InitiativeModel.query.get_or_404(initiative_id)
        deleted_forms_id = unbound(FormModel, initiative_instance, "initiative_id")
        for form_id in deleted_forms_id:
            deleted_sections_id = unbound(SectionModel, None, "form_id", form_id)
            for section_id in deleted_sections_id:
                deleted_questions_id = unbound(QuestionModel, None, "section_id", section_id)
                for question_id in deleted_questions_id:
                    unbound(ItemsQuestionsModel, None, "question_id", question_id)
        initiative_instance.delete()
        db.session.commit()
        return jsonify({"message": "Initiative deleted"}), 200


@blp.route("/entity/initiative/unoccupied")
class InitiativeCollection(MethodView):

    @check_permission(ResourceEnum.INITIATIVE, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, InitiativeSchema(many=True))
    def get(self):
        """ List Initiative """
        initiative_instance = InitiativeModel.query.filter(
            InitiativeModel.axis_id==None).all()
        return initiative_instance
