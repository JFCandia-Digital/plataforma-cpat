import uuid
from config import db
from sqlalchemy.dialects.postgresql import UUID

class PeriodOaeModel(db.Model):
    __tablename__  = "period_oae"
    __table_args__ = (
        db.UniqueConstraint("oae_id", "period_id", "period_oae_state_id", name="period_oae_unq"),
        {"schema": "public"},
    )

    id = db.Column(UUID(as_uuid=True), primary_key=True, nullable=False, default=uuid.uuid4)
    oae_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.oae.id"), nullable=False)
    period_id = db.Column(UUID(as_uuid=True), db.ForeignKey("public.period.id"), nullable=False)
    period_oae_state_id = db.Column(db.Integer, db.ForeignKey("public.period_oae_state.id"), nullable=False, default=5)
    sent_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=db.func.now())
    update_at = db.Column(db.DateTime, nullable=False, default=db.func.now(), onupdate=db.func.now())

