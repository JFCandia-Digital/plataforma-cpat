from marshmallow import Schema, fields


class AuditPeriod(Schema):
    """
    Validacion de parametro de periodo para auditoria
    """

    current_cpat_period_id = fields.Str(required=False)
