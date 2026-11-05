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

    oae_id = fields.Int(required=True)
    perfil_id = fields.Int(required=True)
    a_perfil_id = fields.Int(required=True)


PERFIL_ADMINISTRADOR = 1


def validar_cambio_perfil(body: dict, oae_header) -> tuple | None:
    """
    Reglas de PATCH /usuarios/<user_id>. Devuelve (errores, status) o None si pasa.
    Nadie asigna el perfil Administrador, tampoco a sí mismo; otros cambios de perfil, incluido el propio, sí.
    El oae del header ya lo valida el hook de app.py contra las asignaciones de quien llama
    (el administrador puede indicar cualquiera), así que basta exigir que el body use ese mismo.
    """
    if body["a_perfil_id"] == PERFIL_ADMINISTRADOR:
        return ResponseFactory.forbidden("a_perfil_id", "El perfil Administrador no se puede asignar.")
    oae = _entero(oae_header)
    if oae is None or oae != body["oae_id"]:
        return ResponseFactory.forbidden("oae_id", "Solo puedes gestionar perfiles de tu institución.")
    return None


def validar_edicion_usuario(
    asignaciones: list, rut_objetivo, rut_solicitante, perfil_header, oae_header, estado
) -> tuple | None:
    """
    Reglas de PUT /usuarios/<user_id>. `asignaciones` son las filas {oae_id, perfil_id} del usuario editado.
    El Administrador edita a cualquiera y cada uno edita sus propios datos. El resto, solo usuarios de su
    institución que no sean Administrador, y sin desactivar (estado es global) a quien está en otras.
    Los headers perfil y oae ya los valida el hook de app.py contra las asignaciones de quien llama.
    """
    if _entero(perfil_header) == PERFIL_ADMINISTRADOR:
        return None
    if str(rut_objetivo) == str(rut_solicitante):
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


DATOS_BASICOS_USUARIO = ("rut", "digito_verificador", "nombres", "apellidos", "correo")


def filtrar_usuario_visible(usuario: dict, rut_objetivo, rut_solicitante, perfil_header, oae_header) -> dict:
    """
    Respuesta de GET /usuarios/<user_id> según quién consulta. El Administrador y el propio usuario
    ven todo. El resto ve al usuario con solo los roles de su institución (header oae, validado por el
    hook de app.py); si no pertenece a ella, solo los datos básicos, que Equipo → Nuevo usuario usa
    para precargar el formulario al sumar a alguien que ya existe en otra institución.
    """
    if _entero(perfil_header) == PERFIL_ADMINISTRADOR or str(rut_objetivo) == str(rut_solicitante):
        return usuario
    oae = _entero(oae_header)
    roles = [rol for rol in usuario.get("roles", []) if oae is not None and rol["oae_id"] == oae]
    if roles:
        return {**usuario, "roles": roles}
    return {clave: usuario[clave] for clave in DATOS_BASICOS_USUARIO if clave in usuario}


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
