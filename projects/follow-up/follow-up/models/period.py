from config import db
from sqlalchemy import CheckConstraint
from base_models.models import base_model
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy_softdelete.generate_class import soft_delete_model

BaseModelMixin  = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class PeriodModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "period"
    __table_args__ = (CheckConstraint('end > start'), {'schema': 'public'})

    name        = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False, default="", server_default="")
    start       = db.Column(db.DateTime, nullable=False)
    end         = db.Column(db.DateTime, nullable=False)
    law_id      = db.Column(UUID(as_uuid=True), db.ForeignKey("public.law.id"), nullable=True)
    stages      = db.Column(JSONB, nullable=True)


    # Relationships

    law         = db.relationship('LawModel', back_populates='periods', lazy='subquery')
    period_plan = db.relationship("PeriodPlanModel", back_populates="periods", lazy="noload")
    period_implementation = db.relationship("PeriodImplementationModel", back_populates="periods", lazy="noload")
    generated_files = db.relationship("GeneratedFileModel", back_populates="periods", lazy="noload")



    def to_dict_report(self):
        return {
            'Nombre del período': self.name,
            'Fecha inicio': self.start.date(),
            'Hora inicio (HH:MM)': self.start.time(),
            'Fecha término': self.end.date(),
            'Hora término (HH:MM)': self.end.time(),
            'Iniciativa': self.initiatives
        }
