from enum import Enum
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy_softdelete.generate_class import soft_delete_model
from werkzeug.utils import cached_property
from base_models.models import base_model
from config import db

BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class FormStateEnum(Enum):
    POR_COMENZAR = "Por Comenzar"
    EN_PROCESO = "En Proceso"
    COMPLETADO = "Completado"


class FormModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "form"
    __table_args__ = {'schema': 'public'}

    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False)
    initiative_id = db.Column(
        UUID(as_uuid=True), db.ForeignKey("public.initiative.id"))
    initiative = db.relationship(
        "InitiativeModel", back_populates="form", lazy="subquery")
    section       = db.relationship("SectionModel", back_populates="form", lazy="subquery")
    threshold_1   = db.Column(db.Integer, nullable=True, default=None, server_default=None)
    threshold_2   = db.Column(db.Integer, nullable=True, default=None, server_default=None)
    sequence      = db.Column(db.Integer, nullable=True, default=None)
    form_subgroup = db.relationship("FormSubgroupModel", back_populates="form", lazy="subquery")
    stage         = db.Column(db.Integer, nullable=True, default=1, server_default="1")
    
    @cached_property
    def live_state(self):
        sum_item_responses = sum(
            len(question.item) for section in self.section for question in section.question
        )
        sum_text_responses = sum(
            bool(response.meta_data.get("text_response"))
            for section in self.section for question in section.question
            for response in question.responses
        )
        sum_responses = sum_item_responses + sum_text_responses
        if self.state == FormStateEnum.COMPLETADO:
            return FormStateEnum.COMPLETADO.value
        if sum_responses >= 1:
            return FormStateEnum.EN_PROCESO.value
        return FormStateEnum.POR_COMENZAR.value
