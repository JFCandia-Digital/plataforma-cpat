import typing
from marshmallow import Schema, fields, ValidationError
import io
import os
from marshmallow.exceptions import ValidationError
import pandas as pd


class ValidateQueryStringTransaction(Schema):
    """
    Clase para validar los parametros enviados en el
    servicio de carga de archivos
    """

    oae_id = fields.Int(required=True)
    nombre_original = fields.String(required=True)
    rut = fields.Int(required=True)


class ValidateQueryStringFilter(Schema):
    """
    Clase para validar los querystrings enviados
    al servicio
    """

    oae_id = fields.Int(
        required=True,
        error_messages={
            "required": "El oae_id debe venir como querystring, es obligatorio",
            "null": "No se ha enviado valor en el campo oae_id",
        },
    )


class SecurityHeaders(Schema):
    oae = fields.Int(
        required=True,
        error_messages={"required": "Debe especificar el Id de institución", "null": "Este campo no puede ser nulo"},
    )
    rut = fields.Int(
        required=True,
        error_messages={
            "required": "El rut debe venir como header, es obligatorio",
            "null": "No se ha enviado valor en el campo rut",
        },
    )
    perfil = fields.Int(
        required=True,
        error_messages={
            "required": "El perfil debe venir como header, es obligatorio",
            "null": "No se ha enviado valor en el campo perfil",
        },
    )


class ValidateInstitutionInPathParams(Schema):
    oae_id = fields.Integer(required=True)
