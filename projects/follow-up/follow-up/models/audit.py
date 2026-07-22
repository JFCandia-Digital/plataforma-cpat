from config import db
from sqlalchemy.dialects.postgresql import JSON, UUID


class AuditModel(db.Model):
    __tablename__  = "audit"
    __table_args__ = {'schema': 'public'}

    id = db.Column(db.BigInteger, primary_key=True, nullable=False)
    section = db.Column(db.String(255), nullable=False)
    user_id = db.Column(UUID(as_uuid=True), nullable=False)
    oae_id = db.Column(UUID(as_uuid=True), nullable=False)
    period_id = db.Column(UUID(as_uuid=True), nullable=True)
    affected_record = db.Column(UUID(as_uuid=True), nullable=True)
    meta_data = db.Column(JSON, nullable=False, name='metadata')
    ip_address = db.Column(db.String(255), nullable=True)
    active = db.Column(db.Boolean(), nullable=True, default=True)
    created_at = db.Column(db.DateTime(), nullable=False, default=db.func.now())
    update_at = db.Column(db.DateTime(), nullable=False, default=db.func.now(), onupdate=db.func.now())
    deleted_at = db.Column(db.DateTime(), nullable=True)
