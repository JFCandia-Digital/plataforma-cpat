from marshmallow import Schema, fields, validate


class SecurityHeaders(Schema):
    """
    Clase para validar los parametros que 
    se envian en los headers"""
    
    oae = fields.Int(required=True,error_messages={
        "required" : "Debe especificar el ID de institución",
        "null": "Este campo no puede ser nulo"
    })
    rut = fields.Int(required=True,error_messages={
        "required": "El rut debe venir como header, es obligatorio",
        "null":  "No se ha enviado valor en el campo rut"
    })
    perfil = fields.Int(required=True,error_messages={
        "required": "El perfil debe venir como header, es obligatorio",
        "null":  "No se ha enviado valor en el campo perfil"
    })

class ValidateQueryStringFilter(Schema):
    """
    Clase para validar los querystrings enviados
    al servicio de auditoria
    """
    oae_id = fields.Int(
        required=False, load_default=None,
        error_messages={"error": "El ID de la institución debe ser un número entero"})
    seccion = fields.String(
        required=False, load_default=None,
        error_messages={"error": "La sección debe ser un string"})
    registro_afectado = fields.Int(
        required=False,load_default=None,
        error_messages={"error": "El ID de registro debe ser un entero"})
    fecha_inicio = fields.DateTime(
        required=False,load_default=None,
        error_messages={"error": "Campo fecha con formato incorrecto"})
    fecha_fin = fields.DateTime(
        required=False,load_default=None,
        error_messages={"error": "Campo fecha con formato incorrecto"})


class ValidateQueryStringPagination(Schema):
    """
    Clase para validar los datos de paginacion.
    Este dato es obligatorio.
    """
    regs_pagina = fields.Int(required=True,error_messages={
    "required": "El parametro de cantidad de paginas es obligatorio",
    "null":  "No se ha enviado valor en el campo regs_pagina"
    })
    ultimo_reg= fields.Int(required=False,error_messages={
    "error": "El parametro ultimo registro debe ser un numero entero"
    })


class ValidateQueryStringSorting(Schema):
    """
    Class to validate sorting parameters.
    """
    order_by = fields.Str(
        validate=validate.OneOf(
            ['id', 'institucion_id', 'seccion', 'registro_afectado', 'fecha_creacion'],
            error="Invalid value for 'order_by'. Must be one of: 'id', 'institucion', 'seccion', 'registro_afectado', 'fecha_creacion'"
        ),
        load_default='id'  # Default value if not provided
    )
    order_dir = fields.Str(
        validate=validate.OneOf(
            ['asc', 'desc'],
            error="Invalid value for 'order_dir'. Must be one of: 'asc', 'desc'"
        ),
        load_default='asc'  # Default value if not provided
    )

class ValidateQueryStringDetail(Schema):
    """
    Clase para validar un parametro en querystring
    Este dato es obligatorio
    """
    registro_id = fields.Int(required=True,error_messages={
        "required": "El ID del registro debe ser proporcionado, es obligatorio",
        "null":  "No se ha enviado valor en el campo registro_id"
    })


class AuditRecod(Schema):

    """
    body['usuario_id'], body['institucion_id'], body['seccion'], body['periodo_id'], body['registro_afectado'], body['detalle'], \
                    body['direccion_ip'], body['fecha_creacion']
    """
    usuario_id = fields.Int()
    institucion_id = fields.Int()
    seccion = fields.Int()
    periodo_id = fields.Int()
    registro_afectado = fields.Str()
    detalle = fields.Str()
    direccion_ip = fields.Str()
    fecha_creacion = fields.Str()
    
    
