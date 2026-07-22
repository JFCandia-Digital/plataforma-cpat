from config import db
from base_models.models import base_model
from sqlalchemy_softdelete.generate_class import soft_delete_model
from sqlalchemy.dialects.postgresql import JSON


BaseModelMixin = base_model(db)
SoftDeleteMixin = soft_delete_model(db)


class OAEDb2Model(db.Model, BaseModelMixin, SoftDeleteMixin):
    __tablename__ = "oae"
    __bind_key__ = 'db2'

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