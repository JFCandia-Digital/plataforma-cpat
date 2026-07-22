from flask import request, jsonify
from flask.views import MethodView
from sqlalchemy.exc import SQLAlchemyError
from check_permission import check_permission
from flask_smorest import Blueprint, abort
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum
from config.db import db
from dto import AxisSchema
from models import (
    AxisModel,
    AxisPhase,
    InitiativeModel,
    FormModel,
    SectionModel,
    QuestionModel,
    ItemsQuestionsModel
)
from helpers.utils import unbound


blp = Blueprint("Axis", __name__, description="Axis")


@blp.route("/entity/axis")
class AxisCollection(MethodView):

    @check_permission(ResourceEnum.AXIS, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, AxisSchema(many=True))
    def get(self):
        """ List Axis """
        axis = AxisModel.query.all()
        return axis

    @check_permission(ResourceEnum.AXIS, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.CREATE}', request)
    @blp.arguments(AxisSchema)
    @blp.response(201)
    def post(self, args):
        """ CREATE Axis """
        axis = AxisModel(**args)
        db.session.add(axis)
        db.session.commit()
        return jsonify(axis.id)


@blp.route("/entity/axis/<string:axis_id>")
class AxisCollection(MethodView):

    @check_permission(ResourceEnum.AXIS, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ONE}', request)
    @blp.response(200, AxisSchema)
    def get(self, axis_id):
        axis_instance = AxisModel.query.get_or_404(axis_id)
        return axis_instance

    @check_permission(ResourceEnum.AXIS, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.UPDATE}', request)
    @blp.arguments(AxisSchema)
    @blp.response(200, AxisSchema)
    def put(self, item_data, axis_id):
        try:
            item = AxisModel.query.get_or_404(axis_id)
            if item:
                item.name = item_data["name"]
                item.description = item_data["description"]
                item.law_id = item_data["law_id"]
                item.icon = item_data["icon"]
            else:
                return jsonify({"message": "Item not update."}), 400
            db.session.commit()
            return item
        except SQLAlchemyError:
            abort(500, message="An error occurred while inserting the item.")

    @check_permission(ResourceEnum.AXIS, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.DELETE}', request)
    def delete(self, axis_id):
        axis_instance = AxisModel.query.get_or_404(axis_id)
        #deleted_initiative_id = unbound(InitiativeModel, axis_instance, "axis_id")
        initiatives = InitiativeModel.query.filter_by(axis_id=axis_instance.id).all()
        for initiative in initiatives:
            initiative.axis_id = None

        for initiative in initiatives:
            deleted_forms_id = unbound(FormModel, None, "initiative_id", initiative.id)
            for form_id in deleted_forms_id:
                deleted_sections_id = unbound(SectionModel, None, "form_id", form_id)
                for section_id in deleted_sections_id:
                    deleted_questions_id = unbound(QuestionModel, None, "section_id", section_id)
                    for question_id in deleted_questions_id:
                        unbound(ItemsQuestionsModel, None, "question_id", question_id)
        unbound(AxisPhase, axis_instance, "axis_id")
        axis_instance.delete()
        db.session.commit()
        return jsonify({"message": "Axis deleted"}), 200


@blp.route("/entity/axis/unoccupied")
class AxisCollection(MethodView):

    @check_permission(ResourceEnum.AXIS, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, AxisSchema(many=True))
    def get(self):
        """ List Initiative """
        axis_instance = AxisModel.query.filter(AxisModel.initiative==None).all()
        return axis_instance
