from flask import request, jsonify
from flask.views import MethodView
from sqlalchemy.exc import SQLAlchemyError
from check_permission import check_permission
from flask_smorest import Blueprint, abort
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum
from config.db import db
from dto import ItemSchema
from models import ItemModel, QuestionModel, ItemsQuestionsModel
from helpers import unbound

blp = Blueprint("Item", __name__, description="Item")


@blp.route("/entity/item")
class ItemCollection(MethodView):

    @check_permission(ResourceEnum.ITEM, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, ItemSchema(many=True))
    def get(self):
        item_instace = ItemModel.query.all()
        return item_instace
    
    @check_permission(ResourceEnum.ITEM, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.CREATE}', request)
    @blp.arguments(ItemSchema)
    @blp.response(200, ItemSchema)
    def post(self, args):
        questions_id_list = args.pop("question", None)
        item_instance = ItemModel(**args)
        if questions_id_list:
            questions_instance = QuestionModel.query.filter(
                QuestionModel.id.in_(questions_id_list)).all()
            item_instance.question = questions_instance
        db.session.add(item_instance)
        db.session.commit()
        return jsonify(item_instance.id)

@blp.route("/entity/item/<string:item_id>")
class ItemCollection(MethodView):

    @check_permission(ResourceEnum.ITEM, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.READ_ONE}', request)
    @blp.response(200, ItemSchema)
    def get(self, item_id):
        item_instance = ItemModel.query.get_or_404(item_id)
        return item_instance
    
    @check_permission(ResourceEnum.ITEM, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.UPDATE}', request)
    @blp.arguments(ItemSchema)
    @blp.response(200, ItemSchema)
    def put(self, body, item_id):
        try:
            item_instance = ItemModel.query.get_or_404(item_id)
            if item_instance:
                item_instance.label = body["label"]
                item_instance.value = body["value"]
                item_instance.sequence = body.get("sequence")
                item_instance.selected = body.get("selected")
                if "question" in body:
                    questions_instance = QuestionModel.query.filter(
                        QuestionModel.id.in_(body["question"])).all()
                    item_instance.question = questions_instance
            else:
                return jsonify({"message": "Item not update."}), 400
            db.session.commit()
            return item_instance
        except SQLAlchemyError:
            abort(500, message="An error occurred while inserting the item.")

    @check_permission(ResourceEnum.ITEM, f'{ServiceEnum.FOLLOW_UP}-{PermissionEnum.DELETE}', request)
    def delete(self, item_id):
        item_instance = ItemModel.query.get_or_404(item_id)
        unbound(ItemsQuestionsModel, item_instance, "item_id")
        item_instance.delete()
        db.session.commit()
        return jsonify({"message": "Item deleted"}), 200
