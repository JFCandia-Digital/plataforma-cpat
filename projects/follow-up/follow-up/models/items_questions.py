from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model
from base_models.models import base_model
from config import db

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class ItemsQuestionsModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "items_questions"
    __table_args__ = {'schema': 'public'}

    item_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.item.id"))
    question_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.question.id"))
