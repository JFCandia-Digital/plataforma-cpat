from config import db
from base_models.models import base_model
from sqlalchemy import UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class SubdimensionQuestionModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "subdimensions_questions"
    __table_args__ = (
        UniqueConstraint("subdimension_id", "name", name="criteria_questions_unique"),
        {"schema": "plan"},
    )

    id              = db.Column(UUID(as_uuid=True), primary_key=True)
    subdimension_id = db.Column(UUID(as_uuid=True), db.ForeignKey("plan.subdimensions.id"), nullable=False)
    name            = db.Column(db.Text, nullable=False)
    criteria        = db.Column(db.Text, nullable=False)
    description     = db.Column(db.Text, nullable=True)
    question_id     = db.Column(db.Integer, nullable=True)

    # Relationships
    subdimensions     = db.relationship("SubdimensionModel", back_populates="subdimensions_questions", lazy="subquery")
    questions_results = db.relationship("QuestionResultModel", back_populates="subdimensions_questions", lazy="subquery")
