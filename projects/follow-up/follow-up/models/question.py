from sqlalchemy.dialects.postgresql import UUID, JSON
from sqlalchemy_softdelete.generate_class import soft_delete_model
from sqlalchemy.dialects.postgresql import JSONB
from base_models.models import base_model
from sqlalchemy import Numeric
from config import db

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class QuestionModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "question"
    __table_args__ = {'schema': 'public'}

    section = db.relationship("SectionModel", back_populates="question", lazy="subquery")
    section_id = db.Column(UUID, db.ForeignKey("public.section.id"))
    text = db.Column(db.Text, nullable=False)
    description = db.Column(db.Text, nullable=False, default="", server_default="")
    type = db.Column(db.String(255), nullable=False)
    sequence = db.Column(db.Integer, nullable=True)
    weighing = db.Column(Numeric(10, 1), nullable=True)
    uploap_template = db.Column(db.Text, nullable=True)
    read_only = db.Column(db.Boolean, nullable=True, default=False)
    optional = db.Column(db.Boolean, nullable=True, default=False)
    extension_file = db.Column(JSONB, nullable=False, default=list, server_default='[]')


    # Denominator
    denominator_header = db.Column(db.Text, nullable=True)
    denominator_description = db.Column(db.Text, nullable=True)
    denominator_origen_type = db.Column(db.Text, nullable=True)
    denominator_origen_url = db.Column(db.Text, nullable=True)
    denominator_fixed_response = db.Column(db.Integer, nullable=True)

    # Numerator
    numerator_header = db.Column(db.Text, nullable=True)
    numerator_description = db.Column(db.Text, nullable=True)
    numerator_origen_type = db.Column(db.Text, nullable=True)
    numerator_origen_url = db.Column(db.Text, nullable=True)
    numerator_fixed_response = db.Column(db.Integer, nullable=True)

    # Alternatives
    item = db.relationship(
        "ItemModel", back_populates="question", secondary="public.items_questions", lazy="subquery")

    label = db.Column(db.Text, nullable=False, default="", server_default="")
    component = db.Column(db.String(255), nullable=False, default="", server_default="")
    type_index = db.Column(db.Integer, nullable=True)
    responses = db.relationship("ResponsesModel", back_populates="question", lazy="subquery")
    parent_id = db.Column(db.Text, nullable=True)
    clonable = db.Column(db.Boolean, nullable=True, default=False)
    group_id = db.Column(db.Text, nullable=True)
    read_only = db.Column(db.Boolean, nullable=True, default=False)
    optional = db.Column(db.Boolean, nullable=True, default=False)