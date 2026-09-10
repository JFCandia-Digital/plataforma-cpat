from marshmallow import Schema, fields
from cpat_api.modules.reporte.schemas.constants import REQUIRED_FIELD_ERROR_MESSAGE


#############################################
########## Headers
#############################################
class UserScopeHeaders(Schema):
    """
    Schema to validate resource access headers.
    """
    oae = fields.Int(
        required=True,
        error_messages={
            'required': 'Debe especificar el Id de institución',
            'null': REQUIRED_FIELD_ERROR_MESSAGE
        }
    )
    perfil = fields.Int(
        required=True,
        error_messages={
            'required': 'Debe especificar el perfil de usuario',
            'null': REQUIRED_FIELD_ERROR_MESSAGE
        }
    )
    rut = fields.Int(
        required=True,
        error_messages={
            "required": "El RUT debe venir como header",
            "null": REQUIRED_FIELD_ERROR_MESSAGE
        }
    )


#############################################
########## Query parameters
#############################################
class ReportAPIQueryParameters(Schema):
    """
    Scheme to validate the reports API query parameters.
    """
    is_document = fields.Bool(required=False, data_key='document', default=False)
    cache = fields.Bool(required=False)
    oaeId = fields.Int(required=False)
    isAdmin = fields.Bool(required=False)



class ReportFileAPIQueryParameters(Schema):
    """
    Scheme to validate the reports (consolidated) API query parameters.
    """
    _format = fields.Str(required=True, data_key='format')
    filters = fields.Str(required=False)
    year = fields.Int(required=False)
    period = fields.Int(required=False)
    month = fields.Int(required=False)
