from config import db
from base_models.models import base_model
from sqlalchemy_softdelete.generate_class import soft_delete_model
from sqlalchemy import text

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class ItemModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "item"
    __table_args__ = {'schema': 'public'}


    label = db.Column(db.Text, nullable=False)
    value = db.Column(db.Integer, nullable=False)
    sequence = db.Column(db.Integer, server_default=text("nextval('item_sequence_seq')"))
    selected = db.Column(
        db.Boolean, nullable=False, default=False, server_default='false')
    question = db.relationship(
        "QuestionModel",
        back_populates="item",
        secondary="public.items_questions",
        lazy="subquery"
    )
    child_load = db.Column(db.Boolean, nullable=True, default=False)
    child_structure = db.Column(db.Text, nullable=True)
