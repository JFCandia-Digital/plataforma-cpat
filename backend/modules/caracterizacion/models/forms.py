from marshmallow import Schema, fields, EXCLUDE, INCLUDE, pre_load, ValidationError
from datetime import datetime
import hmac
import os, pytz

TIME_ZONE = os.getenv('TIME_ZONE','Chile/Continental')
TIME_FORMAT = os.getenv('TIME_FORMAT', "%Y-%m-%d %H:%M:%S")
MSG_FIELD_REQUIRED = "El campo es obligatorio"
# Sin variable definida queda None: _api_key_valida rechaza cualquier api-key (incluida la vacía)
API_KEY_CORRECTA = os.getenv("NOTIFICADOR_API_KEY") or None
santiagoTz = pytz.timezone(TIME_ZONE)

import logging
logger = logging.getLogger(__name__)


class SecurityHeaders(Schema):

    oae = fields.Int(required=True,error_messages={
        "required" : "Debe especificar el Id de institución",
        "null": "Este campo no puede ser nulo"
    })
    rut = fields.Int(required=True,error_messages={
        "required": "El rut debe venir como header, es obligatorio",
        "null":  "No se ha enviado ningún valor en el campo rut"
    })
    perfil = fields.Int(required=True,
        error_messages={ "required": "El header que identifica el perfil del usuario es obligatorio" })


tipo_pa_domain = lambda x : x in ['PA','TR','PT']

class FormularioPA(Schema):
    nombre_proceso_administrativo = fields.String()
    tipo_procedimiento = fields.String(required=True,validate=tipo_pa_domain)
    id_institucion = fields.Int(required=False)
    descripcion = fields.String(validate=(lambda x: len(x) != 0 ),
                                error_messages={'validator_failed' : 'largo no puede ser cero'})
    fecha_creacion = fields.DateTime(load_default=datetime.now(santiagoTz).strftime(TIME_FORMAT))
    fecha_actualizacion = fields.DateTime(load_default=datetime.now(santiagoTz).strftime(TIME_FORMAT))

class TramiteRnt(Schema):
    '''
    Utilizado para procesar los tramites de RNT.
    Campos solicitados por Antonio Mora en fecha 7 de set del 2023:
    - nombre_proceso_administrativo
    - codigo_rnt
    - descripcion (puede ser null)
    Campos solicitados por Antonio Mora en fecha 2 de oct del 2023:
    - codigo: el codigo alfanumerico de la institucion
    '''
    codigo_rnt = fields.String(
        required=True,
        error_messages={'required': MSG_FIELD_REQUIRED}
    )
    codigo_institucion = fields.String(
        required=True,
        error_messages={'required': MSG_FIELD_REQUIRED}
    )
    descripcion = fields.String(allow_none=True, load_default=None)
    nombre_proceso_administrativo = fields.String(allow_none=True, load_default=None)


class FiltroProcedimientos(Schema):
    id_pa = fields.String(required=False,validate=(lambda x : len(x) > 0))
    oae = fields.Int(required=False)
    tipo_procedimiento = fields.String(required=False,validate=tipo_pa_domain)

"""
Estructura de datos para preguntas
"""
class Metadata(Schema):
    id_alternativas_escogidas = fields.List(fields.Raw(),required=True)
    texto_libre = fields.String(required=True, allow_none=True)

"""
Formulario de preguntas integracion front back
"""
class FormularioPreguntas(Schema):
    class Meta:
        unknown = INCLUDE
    id_procedimiento = fields.Integer(required=False)
    rut_creador = fields.Integer(required=True)
    id_pregunta = fields.Integer(required=True)
    id_alternativa = fields.Integer(required=False,allow_none=True)
    indice = fields.Integer(required=False)
    is_complete = fields.Boolean(required=False,load_default=False)
    tipo_respuesta_render = fields.String(required=False)
    valida = fields.Boolean(required=False)
    metadata = fields.Nested(Metadata)

class Alternativa(Schema):
    class Meta:
        unknown = INCLUDE
    carga_hijo=fields.Boolean(required=True,allow_none=True)
    descripcion=fields.String(required=False,allow_none=True)
    id_alternativa=fields.Integer(required=True)
    id_pregunta=fields.Integer(required=True)
    id_preguntas_hijas=fields.String(required=False,allow_none=True)
    indice = fields.Integer(required=False)
    institucion=fields.String(required=False,allow_none=True)
    labels=fields.String(required=False,allow_none=True)

class Pregunta(Schema):
    class Meta:
        unknown = INCLUDE
    alternativas= fields.List(fields.Nested(Alternativa))
    tooltip_descripcion = fields.String()
    etiqueta_pregunta= fields.Raw() #Puede que sea ingteger o string
    id_pregunta = fields.Integer(required=True)
    id_pregunta_padre=fields.Integer(required=False, allow_none=True, load_default=None)
    indice = fields.Integer(required=False)
    pregunta=fields.String(required=True)
    seccion=fields.String()
    tipo_respuesta_render=fields.String(required=True)
    tipo_validacion = fields.String()
    habilitada = fields.Boolean()

    @pre_load
    def limpiar_valores_padre(self, data, **kwargs):
        # Si el JSON trae la llave "padre"
        if "id_pregunta_padre" in data:
            # Si el valor enviado es 0, un texto vacío "" o null, lo convertimos a None
            if data["id_pregunta_padre"] in (0, "0", "", None):
                data["id_pregunta_padre"] = None
        return data

class SchemaPreguntas(Schema):
    id_procedimiento = fields.Integer()
    tipo_procedimiento = fields.String(validate=tipo_pa_domain)
    estado = fields.String()
    id_institucion = fields.Integer()
    fecha_creacion = fields.DateTime()
    fecha_actualizacion = fields.DateTime()
    preguntas = fields.List(
            fields.Dict(keys=fields.String(),values=fields.List(
                fields.Nested(Pregunta))))
    edicion_tipo_pa_habilitada = fields.Boolean()
    
"""
Esta es la respuesta a consultas por pregunta en 
la cuál  no se le ingresan datos como oae o tipo de pa
"""
class SchemaPreguntasGeneral(Schema):
    preguntas = fields.List(
            fields.Dict(keys=fields.String(),values=fields.List(
                fields.Nested(Pregunta))))

class ItemPregunta(Schema):
    seccion = fields.Nested(Pregunta)


""""
Integración con servicios de estilo Ajax para el formulario.
"""

class ListItem(Schema):

    key = fields.String(required=True)
    value = fields.String(required=True)


"""
Validacion de preguntas habilitadas
"""
class PreguntasHabilitadas(Schema):
    periodo_id = fields.Integer(required=True, allow_none=True)
    periodo_abierto = fields.Boolean(required=True)
    preguntas_habilitadas = fields.List(fields.Integer())

    class Meta:
        unknown = EXCLUDE



class ValidateQueryStringAPINotificador(Schema):
    """
    Clase para validar querystrings enviados
    al servicio API Notificador
    """
    codigo_institucion = fields.String(required=True,error_messages={
        "required": "El codigo_institucion debe venir como querystring, es obligatorio",
        "null":  "No se ha enviado valor en el campo codigo_institucion"
    })

class ValidateQueryStringIdAPINotificador(Schema):
    """
    Clase para validar querystrings enviados al servicio API Notificador
    """
    id = fields.String(required=True, error_messages={
        "required": "El id debe venir como querystring, es obligatorio",
        "null":  "No se ha enviado valor en el campo codigo_institucion"
    })

def _api_key_valida(valor):
    # compare_digest tarda lo mismo sin importar en qué carácter difiere (evita ataques de tiempo)
    if not API_KEY_CORRECTA or not hmac.compare_digest(valor.encode(), API_KEY_CORRECTA.encode()):
        raise ValidationError("La API Key proporcionada es incorrecta o no está autorizada")


class ValidateApiKeyNotificador(Schema):
    """
    Clase para validar querystrings enviados al servicio API Notificador
    """
    api_key = fields.String(required=True,
                            data_key="X-API-Key",
                            validate=_api_key_valida,
                            error_messages={"required": "El key debe en el header (X-API-Key)",
                                            "null":  "No viene api_key en cabecera"})
