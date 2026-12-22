from marshmallow import Schema, fields, validate, pre_load


class ValidateQuestion(Schema):
    """
    Clase para validar las columnas y los tipos de datos del body
    cuando el metodo es PUT
    """

    pregunta = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=150),
        error_messages={"null": "La pregunta es obligatoria."},
    )
    tooltip_descripcion = fields.Str(required=True, allow_none=True, validate=validate.Length(max=500))
    descripcion_api = fields.Str(required=True, allow_none=True, validate=validate.Length(max=1500))
    activo = fields.Bool(required=True)

    @pre_load
    def limpiar_espacios(self, data, **kwargs):
        """
        Quita los espacios al inicio y al final de los textos; si solo tenían espacios, quedan en null.
        Tooltip y descripción aceptan null; la pregunta no (es obligatoria).
        """
        data = dict(data)
        for campo in ("pregunta", "tooltip_descripcion", "descripcion_api"):
            if isinstance(data.get(campo), str):
                data[campo] = data[campo].strip() or None
        return data
