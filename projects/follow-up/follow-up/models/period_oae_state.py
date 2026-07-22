from config import db

class PeriodOaeStateModel(db.Model):
    __tablename__  = "period_oae_state"
    __table_args__ = {'schema': 'public'}

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True, nullable=False)
    name = db.Column(db.String(255), nullable=False, unique=True)
    active = db.Column(db.Boolean, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=db.func.now())
    update_at = db.Column(db.DateTime, nullable=False, default=db.func.now(), onupdate=db.func.now())
    deleted_at = db.Column(db.DateTime, nullable=True)

    # Relationships
    period_plan = db.relationship("PeriodPlanModel", back_populates="period_oae_state", lazy="subquery")
    period_implementation = db.relationship("PeriodImplementationModel", back_populates="period_oae_state", lazy="subquery")

