from marshmallow import Schema, fields

class CertificadosSchema(Schema):
    codigo_tramite     = fields.Str(required=True, dump_only=False)
    certificado        = fields.Str(allow_none=True)
    institucion        = fields.Str(allow_none=True)
    codigo_institucion = fields.Str(allow_none=True)
    estado             = fields.Str(allow_none=True)