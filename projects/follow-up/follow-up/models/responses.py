from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model
from base_models.models import base_model
from sqlalchemy.dialects.postgresql import JSON
from config import db

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)

class ResponsesModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "responses"
    __table_args__ = {'schema': 'public'}

    question_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.question.id"))
    oae_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.oae.id"))
    item_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.item.id"))
    meta_data = db.Column(JSON, nullable=True,  name='metadata')
    index_question = db.Column(db.Integer, nullable=True)
    weighing = db.Column(db.Integer, nullable=True)
    question = db.relationship("QuestionModel", back_populates="responses")
