from config import db
from base_models.models import base_model
from sqlalchemy import UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class QuestionResultModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "questions_results"
    __table_args__ = (
        UniqueConstraint("question_id", "oae_id", name="questions_results_unique"),
        {"schema": "plan"},
    )

    id            = db.Column(UUID(as_uuid=True), primary_key=True)
    question_id   = db.Column(UUID(as_uuid=True), db.ForeignKey("plan.subdimensions_questions.id"), nullable=False)
    oae_id        = db.Column(UUID(as_uuid=True), db.ForeignKey("public.oae.id"), nullable=False)
    result        = db.Column(db.Text, nullable=False)
    score_result  = db.Column(db.Integer, nullable=True)
    result_level  = db.Column(db.String, nullable=True)

    # Relationships
    subdimensions_questions = db.relationship("SubdimensionQuestionModel", back_populates="questions_results", lazy="subquery")
    oae                     = db.relationship("OaeModel", back_populates="questions_results", lazy="subquery")

