import uuid
from sqlalchemy.dialects.postgresql import UUID


def base_model(db):
    class BaseModelMixin():
        id = db.Column(UUID(as_uuid=True),
                       primary_key=True, default=uuid.uuid4)
        active = db.Column(db.Boolean, default=True)
        created_at = db.Column(
            db.DateTime, nullable=False, default=db.func.now())
        update_at = db.Column(db.DateTime, nullable=False,
                              default=db.func.now(), onupdate=db.func.now())
    return BaseModelMixin
