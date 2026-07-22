from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy_softdelete.generate_class import soft_delete_model
from base_models.models import base_model
from config import db

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class SectionModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "section"
    __table_args__ = {'schema': 'public'}

    name = db.Column(db.String(255))
    description = db.Column(db.Text)
    form_id = db.Column(UUID, db.ForeignKey("public.form.id"))
    form = db.relationship("FormModel", back_populates="section", lazy="subquery")
    question = db.relationship(
        "QuestionModel",
        back_populates="section",
        order_by="asc(QuestionModel.type_index)",
        lazy="subquery"
    )
    sequence = db.Column(db.Integer, nullable=True)
