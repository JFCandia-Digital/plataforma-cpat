from marshmallow import Schema, fields, EXCLUDE


class PreguntasHabilitadas(Schema):
    periodo_id = fields.Integer(required=True, allow_none=True)
    periodo_abierto = fields.Boolean(required=True)
    preguntas_habilitadas = fields.List(fields.Integer())

    class Meta:
        unknown = EXCLUDE
