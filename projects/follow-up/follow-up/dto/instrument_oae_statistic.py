from marshmallow import fields
from .base import BaseModelSchema


class InstrumentOaeStatisticSchema(BaseModelSchema):
    id = fields.UUID(required=True)
    instrument_id = fields.UUID(required=True)
    oae_id = fields.UUID(required=True)
    statistic = fields.Dict(allow_none=True)
    not_applicable = fields.Boolean(allow_none=True)


