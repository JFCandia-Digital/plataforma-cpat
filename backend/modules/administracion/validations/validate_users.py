from marshmallow import Schema, fields, validate, ValidationError

from backend.modules.administracion.utils.responses_factory import ResponseFactory


class RutLenValidator(validate.Validator):
    """
    Valida que la fecha de inicio no sea anterior a este momento
    """

    def __call__(self, value):
        if value < 999999 or value > 100000000:
            raise ValidationError("El rut debe tener 7 u 8 dígitos.")


class ValidateQueryStringUsers(Schema):
    """
    Clase para aceptar los criterios de busqueda que enviara el front
    """

    rut = fields.Int(required=False)
    perfil_id = fields.Int(required=False)
    oae_id = fields.Int(required=False)


class ValidateCreateUsers(Schema):
    """
    Clase para validar las columnas y los tipos de datos del body
    cuando el metodo es POST
    """

    rut = fields.Int(required=True, validate=RutLenValidator())
    digito_verificador = fields.Str(required=True, validate=validate.Length(min=1, max=1))
    nombres = fields.Str(required=True)
    apellidos = fields.Str(required=True)
    correo = fields.Email(required=True)
    estado = fields.Bool(required=True)
    perfil_id = fields.Int(required=True)
    oae_id = fields.Int(required=True)


class ValidateModUsers(Schema):
    """
    Clase para validar las columnas y los tipos de datos del body
    cuando el metodo es PUT
    """

    nombres = fields.Str(required=True)
    apellidos = fields.Str(required=True)
    correo = fields.Email(required=True)
    estado = fields.Bool(required=True)
    perfil_id = fields.Int(required=True)


class ValidateModUserProfile(Schema):
    """
    Clase para validar las columnas y los tipos de datos del body
    cuando el metodo es PATCH
    """

    oae_id = fields.Int(required=True, strict=True)
    perfil_id = fields.Int(required=True, strict=True)
    a_perfil_id = fields.Int(required=True, strict=True)


PERFIL_ADMINISTRADOR = 1
PERFILES_ASIGNABLES_NO_ADMIN = {3, 4, 8}


def validar_cambio_perfil(
    body: dict, oae_header, perfil_header=None, rut_objetivo=None, rut_solicitante=None
) -> tuple | None:
    """
    Reglas de PATCH /usuarios/<user_id>. Devuelve (errores, status) o None si pasa.
    Nadie asigna el perfil Administrador. Un no-Admin no puede modificar su propio perfil,
    ni cambiar asignaciones de un Administrador (perfil_id == 1), ni asignar perfiles fuera de
    PERFILES_ASIGNABLES_NO_ADMIN (AI, E, II), y solo dentro de su propia institución (oae_header).
    """
    if body["a_perfil_id"] == PERFIL_ADMINISTRADOR:
        return ResponseFactory.forbidden("a_perfil_id", "El perfil Administrador no se puede asignar.")

    perfil = _entero(perfil_header)
    if perfil is None:
        return ResponseFactory.forbidden("perfil", "Perfil de solicitante inválido.")

    if perfil != PERFIL_ADMINISTRADOR:
        if rut_objetivo is not None and rut_solicitante is not None and str(rut_objetivo) == str(rut_solicitante):
            return ResponseFactory.forbidden("rut", "No puedes modificar tu propio perfil.")
        if body["perfil_id"] == PERFIL_ADMINISTRADOR:
            return ResponseFactory.forbidden(
                "perfil_id", "Solo un Administrador puede modificar un perfil Administrador."
            )
        if body["a_perfil_id"] not in PERFILES_ASIGNABLES_NO_ADMIN:
            return ResponseFactory.forbidden("a_perfil_id", "No tienes permisos para asignar este perfil.")

    oae = _entero(oae_header)
    if oae is None or oae != body["oae_id"]:
        return ResponseFactory.forbidden("oae_id", "Solo puedes gestionar perfiles de tu institución.")
    return None


def validar_edicion_usuario(
    asignaciones: list,
    rut_objetivo,
    rut_solicitante,
    perfil_header,
    oae_header,
    estado,
    estado_actual: bool | None = None,
) -> tuple | None:
    """
    Reglas de PUT /usuarios/<user_id>. `asignaciones` son las filas {oae_id, perfil_id} del usuario editado.
    El Administrador edita a cualquiera. El resto puede editar sus propios datos personales sin modificar
    su estado, o editar usuarios de su institución que no sean Administrador, sin desactivar (estado es
    global) a quien está en otras instituciones.
    """
    if _entero(perfil_header) == PERFIL_ADMINISTRADOR:
        return None
    if not isinstance(estado, bool):
        return ResponseFactory.forbidden("estado", "El campo estado debe ser booleano.")
    if str(rut_objetivo) == str(rut_solicitante):
        if estado_actual is not None and estado is not estado_actual:
            return ResponseFactory.forbidden("estado", "No puedes modificar el estado de tu propia cuenta.")
        if estado is True and estado_actual is None:
            return ResponseFactory.forbidden("estado", "No puedes modificar el estado de tu propia cuenta.")
        return None
    oae = _entero(oae_header)
    if oae is None:
        return ResponseFactory.forbidden("oae_id", "Solo puedes modificar usuarios de tu institución.")
    if any(a["perfil_id"] == PERFIL_ADMINISTRADOR for a in asignaciones):
        return ResponseFactory.forbidden("rut", "No puedes modificar a un Administrador.")
    if not any(a["oae_id"] == oae for a in asignaciones):
        return ResponseFactory.forbidden("oae_id", "Solo puedes modificar usuarios de tu institución.")
    if estado is False and any(a["oae_id"] != oae for a in asignaciones):
        return ResponseFactory.forbidden(
            "estado", "El usuario pertenece a otras instituciones: quítale el perfil de la tuya en vez de desactivarlo."
        )
    return None


def validar_quitar_perfil(oae_id, perfil_id, perfil_header, oae_header) -> tuple | None:
    """
    Reglas de DELETE /usuarios/<user_id>?oae_id=&perfil_id=. El Administrador quita cualquier perfil;
    el resto, solo perfiles de su institución (header oae, validado por el hook de app.py) y nunca
    el perfil Administrador.
    """
    if _entero(perfil_header) == PERFIL_ADMINISTRADOR:
        return None
    if _entero(perfil_id) == PERFIL_ADMINISTRADOR:
        return ResponseFactory.forbidden("perfil_id", "Solo un Administrador puede quitar el perfil Administrador.")
    oae = _entero(oae_header)
    if oae is None or oae != _entero(oae_id):
        return ResponseFactory.forbidden("oae_id", "Solo puedes quitar perfiles de tu institución.")
    return None


DATOS_BASICOS_USUARIO = ("rut", "digito_verificador", "nombres", "apellidos")
PERFILES_CREACION_EQUIPO = {2}


def filtrar_usuario_visible(usuario: dict, rut_objetivo, rut_solicitante, perfil_header, oae_header) -> dict | None:
    """
    Respuesta de GET /usuarios/<user_id> según quién consulta. El Administrador y el propio usuario
    ven todo. El resto ve al usuario con solo los roles de su institución (header oae, validado por el
    hook de app.py). Si no pertenece a su institución, solo quienes pueden crear usuarios en equipo
    (CTD) reciben datos básicos mínimos para precargar el formulario de alta; el resto recibe None (404)
    para evitar enumeración de usuarios y fuga de datos personales.
    """
    perfil = _entero(perfil_header)
    if perfil == PERFIL_ADMINISTRADOR or str(rut_objetivo) == str(rut_solicitante):
        return usuario
    oae = _entero(oae_header)
    roles = [rol for rol in usuario.get("roles", []) if oae is not None and rol["oae_id"] == oae]
    if roles:
        return {**usuario, "roles": roles}
    if perfil in PERFILES_CREACION_EQUIPO:
        return {clave: usuario[clave] for clave in DATOS_BASICOS_USUARIO if clave in usuario}
    return None


def _entero(valor) -> int | None:
    try:
        return int(valor)
    except (TypeError, ValueError):
        return None


class ValidateDeleteUser(Schema):
    """
    Clase para validar que se envie en query string params la
    institucion y el perfil cuando el metodo es DELETE
    """

    oae_id = fields.Int(required=True)
    perfil_id = fields.Int(required=True)
