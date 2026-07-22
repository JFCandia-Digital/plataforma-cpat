from config import db
from base_models.models import base_model
from sqlalchemy_softdelete.generate_class import soft_delete_model
from sqlalchemy.dialects.postgresql import JSON


BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class OaeModel(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__  = "oae"
    __table_args__ = {'schema': 'public'}

    codigo = db.Column(db.String(255), nullable=False, unique=True)
    grupo_institucion = db.Column(db.String(255), nullable=True)
    codigo_oae = db.Column(db.Integer, nullable=True)
    descripcion = db.Column(db.String(255), nullable=False) # nombres institucion
    fecha_cambio = db.Column(db.String(255), nullable=True)
    fecha_fin = db.Column(db.String(255), nullable=True)
    fecha_inicio = db.Column(db.String(255), nullable=True)
    id_codificacion = db.Column(db.Integer, nullable=True)
    info_extra = db.Column(JSON, nullable=True)
    padre = db.Column(db.Integer, nullable=True)
    id_codigo_padre_jerarquico = db.Column(db.Integer, nullable=True)
    secuencia = db.Column(db.Integer, nullable=True)
    identificador = db.Column(db.String(255), nullable=True)
    vigente = db.Column(db.Boolean, nullable=True)
    codigo_dipres = db.Column(db.String(255), nullable=True)

    #new relationships
    subdimensions_scores_oaes   = db.relationship("SubdimensionScoreOaeModel", back_populates="oae", lazy="noload")
    questions_results           = db.relationship("QuestionResultModel", back_populates="oae", lazy="noload")
    instruments_oaes_statistics = db.relationship("InstrumentOaeStatisticModel", back_populates="oae", lazy="noload")
    initiatives_oaes            = db.relationship("InitiativeOaeModel", back_populates="oae", lazy="noload")
    period_plan                 = db.relationship("PeriodPlanModel", back_populates="oae", lazy="noload")
    oae_objetives               = db.relationship("OaeObjetiveModel", back_populates="oae", lazy="noload")
    period_implementation       = db.relationship("PeriodImplementationModel", back_populates="oae", lazy="noload")
    oae_dipres_code             = db.relationship("OaeDipresCodeModel", back_populates="oae", lazy="noload")
    oae_implementation_progress = db.relationship("OaeImplementationProgressModel", back_populates="oae", lazy="noload")
    generated_files             = db.relationship("GeneratedFileModel", back_populates="oae", lazy="noload")



    def touch(self):
        with db.engine.connect() as conn:
            stmt = db.update(OaeModel).where(OaeModel.id == self.id)
            conn.execute(stmt)

    def to_dict_report(self):
        return {
            'Código': self.codigo,
            'Nombre Institución': self.descripcion,
            'Ministerio': self.info_extra["ministerio_seguimiento"] if "ministerio_seguimiento" in self.info_extra else '',
            'Sigla': self.info_extra["sigla"] if "sigla" in self.info_extra else '',
            'Grupo': self.grupo_institucion
        }

    def to_dict(self):
        data = self.__dict__.copy()
        data.pop('_sa_instance_state', None)
        return data