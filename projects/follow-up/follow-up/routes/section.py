from flask import request, jsonify
from flask.views import MethodView
from sqlalchemy.exc import SQLAlchemyError
from check_permission import check_permission
from flask_smorest import Blueprint, abort
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum
from config.db import db
from dto import SectionSchema
from models import SectionModel, QuestionModel, ItemsQuestionsModel
from helpers.utils import unbound


blp = Blueprint("Section", __name__, description="Section")


@blp.route("/entity/section")
class SectionCollection(MethodView):

    @check_permission(ResourceEnum.SECTION, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, SectionSchema(many=True))
    def get(self):
        """ List Section """
        sections = SectionModel.query.all()
        return sections

    @check_permission(ResourceEnum.SECTION, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.CREATE}', request)
    @blp.arguments(SectionSchema)
    @blp.response(200, SectionSchema)
    def post(self, args):
        section_instance = SectionModel(**args)
        db.session.add(section_instance)
        db.session.commit()
        return section_instance


@blp.route("/entity/section/<string:section_id>")
class SectionCollection(MethodView):

    @check_permission(ResourceEnum.SECTION, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ONE}', request)
    @blp.response(200, SectionSchema)
    def get(self, section_id):
        section_instance = SectionModel.query.get_or_404(section_id)
        return section_instance

    @check_permission(ResourceEnum.SECTION, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.DELETE}', request)
    def delete(self, section_id):
        section_instance = SectionModel.query.get_or_404(section_id)
        deleted_questions_id = unbound(QuestionModel, section_instance, "section_id")
        for id in deleted_questions_id:
            unbound(ItemsQuestionsModel, None, "question_id", id)
        section_instance.delete()
        db.session.commit()
        return jsonify({"message": "Section Deleted"}), 200
