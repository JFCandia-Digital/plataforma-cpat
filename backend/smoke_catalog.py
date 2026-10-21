"""Flujos del monolito cert interpretados desde las rutas Flask y el SPA.

Cada Probe es un chequeo que el panel puede repetir con curl.
No se marca un 500 como éxito: si el errorhandler del módulo convierte
un 401 de JWT en 500, queda como aviso (la ruta existe, el status miente).

Cómo leer veredictos y el JSON editable: docs/smoke.md.
Cuerpos de escritura cubren el formulario SPA y deben fallar por regla de
negocio (no por clave ausente). missing_required_fields nombra el hueco.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

AUTH_MARKERS = (
    "missing authorization",
    "authorization header",
    "falta header",
    "debe especificar",
    "el rut debe venir",
    "el header que identifica el perfil",
    "token requerido",
    "code y state",
)

# Mismo body que pages/management/periods/newperiod (ValidateCreatePeriods / cpat.periodos).
# fecha_fin < fecha_inicio: 400 de schema, sin INSERT ni cron.
PERIOD_CREATE_BODY = {
    "nombre": "smoke-schema",
    "fecha_inicio": "2099-06-01T10:00",
    "fecha_fin": "2099-01-01T10:00",
    "transacciones": False,
    "perfil_cierre": 3,
    "nivel_notificacion": 0,
    "excepcion": False,
    "preguntas_deshabilitadas": [],
}

# newuser / ValidateCreateUsers. correo inválido: 400 Email(), no INSERT.
USER_CREATE_BODY = {
    "rut": 1111111,
    "digito_verificador": "K",
    "nombres": "smoke",
    "apellidos": "schema",
    "correo": "no-es-email",
    "estado": True,
    "perfil_id": 1,
    "oae_id": "{oae}",
}

# postUploadUser / ValidateBulkLoad. extensión ≠ xlsx: 400, no encola.
BULK_USERS_BODY = {"archivo": "smoke.txt"}

# newcontent / Documento. publication_date vacío: validates_schema, no INSERT.
DOC_POST_BODY = {
    "title": "smoke-schema",
    "doc_description": "smoke",
    "publication_date": "",
    "document_size_mb": 1,
    "doc_type": 3,
    "document_type": "pdf",
}

# help/form/add / FaqSchema. question < 3: 400 de largo, no INSERT.
FAQ_POST_BODY = {
    "question": "x",
    "answer": "x",
    "is_active": True,
}

_MISSING_MARKERS = (
    "missing data for required field",
    "es obligatorio",
    "campo obligatorio",
    "required field",
)
_CAMPO_RE = re.compile(
    r"campo\s+['\"]?([a-zA-Z_][\w]*)['\"]?\s+es obligatorio",
    re.I,
)


def missing_required_fields(text: str, request_body=None) -> list[str]:
    """Claves ausentes según marshmallow/webargs.

    Si la clave ya iba en el JSON (aunque vacía a propósito, p.ej. publication_date: \"\"),
    no se trata como hueco del formulario: es regla de negocio y no debe INSERT.
    """
    if not text:
        return []
    found: list[str] = []

    def consider(key, val) -> None:
        msgs: list[str] = []
        if isinstance(val, list):
            msgs = [str(x) for x in val]
        elif isinstance(val, str):
            msgs = [val]
        elif isinstance(val, dict):
            walk(val)
            return
        blob = " ".join(msgs).lower()
        if any(marker in blob for marker in _MISSING_MARKERS):
            found.append(str(key))

    def walk(obj) -> None:
        if isinstance(obj, dict):
            for key, val in obj.items():
                if key in {"errors", "json", "query", "headers", "messages"} and isinstance(val, dict):
                    walk(val)
                    continue
                if key in {"status", "code", "message"}:
                    if isinstance(val, dict):
                        walk(val)
                    continue
                consider(key, val)
        elif isinstance(obj, list):
            for item in obj:
                walk(item)

    try:
        walk(json.loads(text))
    except Exception:
        pass
    for match in _CAMPO_RE.finditer(text):
        found.append(match.group(1))
    out: list[str] = []
    seen: set[str] = set()
    present = set(request_body.keys()) if isinstance(request_body, dict) else set()
    for key in found:
        if key in seen or key in present:
            continue
        seen.add(key)
        out.append(key)
    return out



@dataclass(frozen=True)
class Probe:
    id: str
    group: str
    title: str
    method: str
    path: str
    kind: str
    flow: str
    why: str
    target: str = "api"
    query: str = ""
    json_body: dict | list | None = None
    extra_headers: dict = field(default_factory=dict)
    # Pantalla del SPA que hace la llamada; check_permission la lee de Current-path.
    current_path: str = ""
    scopes: tuple[str, ...] = ("incluster", "public")
    auth: str = ""
    public: bool | None = None
    bypass: str = ""


def _p(
    id: str,
    group: str,
    title: str,
    method: str,
    path: str,
    kind: str,
    flow: str,
    why: str,
    **kwargs,
) -> Probe:
    return Probe(
        id=id,
        group=group,
        title=title,
        method=method,
        path=path,
        kind=kind,
        flow=flow,
        why=why,
        **kwargs,
    )


HTTP_PROBES: tuple[Probe, ...] = (
    _p(
        "salud-health",
        "Salud",
        "Liveness del API",
        "GET",
        "/health",
        "ok200",
        "Sonda del pod y del ALB. Gunicorn responde JSON sin JWT.",
        "200 y {\"status\":\"ok\",\"app\":\"cpat-api\"}. Si redirige a HTTPS, FORCE_HTTPS está mal.",
    ),
    _p(
        "salud-ready",
        "Salud",
        "Readiness del API",
        "GET",
        "/ready",
        "ok200",
        "Sonda de Kubernetes. El Deployment no queda Ready si esto no es 200.",
        "200 y {\"status\":\"ready\"}.",
    ),
    _p(
        "salud-docs",
        "Salud",
        "Swagger UI",
        "GET",
        "/docs",
        "swagger",
        "flask-smorest en /docs (devel). Talisman debe dejar pasar cdn.jsdelivr.net; si no, pantalla en blanco. Política: backend/swagger_policy.py.",
        "200 HTML swagger-ui y CSP con cdn.jsdelivr.net. 404 = imagen vieja (la UI estaba en /docs-spec/docs).",
    ),
    _p(
        "salud-docs-alias",
        "Salud",
        "Alias /docs-spec/docs → /docs",
        "GET",
        "/docs-spec/docs",
        "redirect",
        "Bookmark del empaquetado anterior. No es una segunda UI. install_swagger_aliases en swagger_policy.",
        "302 a /docs. Si es HTML de Nuxt, el Ingress no publica /docs-spec.",
    ),
    _p(
        "auth-local-apagado",
        "Auth y ClaveÚnica",
        "Login local deshabilitado en cert",
        "POST",
        "/auth/local",
        "cert_off",
        "Ayuda de laptop. Solo ENVIRONMENT=local|dev|devel. En cert no puede emitir JWT de un RUT.",
        "404 {\"detail\":\"disabled\"}. Un 200 en cert es un agujero.",
        json_body={"rut": "44444444"},
    ),
    _p(
        "auth-oauth",
        "Auth y ClaveÚnica",
        "Arranque OAuth ClaveÚnica",
        "GET",
        "/oauth",
        "redirect",
        "Módulo autenticacion (devel): el SPA entra con GET /oauth. Redirige al authorize de ClaveÚnica.",
        "302/301 hacia accounts.claveunica.gob.cl. Si es 500, faltan CLAVE_UNICA_* en el pod.",
        scopes=("incluster", "public"),
    ),
    _p(
        "auth-callback-api",
        "Auth y ClaveÚnica",
        "Callback Flask de ClaveÚnica",
        "GET",
        "/callback/claveunica",
        "flask400",
        "ClaveÚnica vuelve aquí (Ingress API order 20). Sin code/state en Redis → 400 Expired State. No debe ser HTML del Nuxt.",
        "400 Expired State. Un 200 HTML del SPA significa que /callback quedó en el Ingress del front.",
        target="api",
        scopes=("incluster", "public"),
    ),
    _p(
        "spa-home",
        "SPA",
        "Portada",
        "GET",
        "/",
        "spa",
        "Ingress order 100. El usuario entra a la app.",
        "200 HTML del Nuxt (DOCTYPE o <html).",
        target="front",
    ),
    _p(
        "spa-callback",
        "SPA",
        "Vuelta con JWT (auth/callback)",
        "GET",
        "/auth/callback",
        "spa",
        "El módulo autenticacion redirige aquí con ?token=&rut=. El Manager lee esos query params.",
        "200 HTML del SPA. Si responde Flask, el Ingress del API publicó /auth.",
        target="front",
    ),
    _p(
        "spa-home-app",
        "SPA",
        "Home autenticado (ruta Vue)",
        "GET",
        "/home",
        "spa",
        "Página pages/home. No está en el Ingress del API.",
        "200 HTML del SPA.",
        target="front",
        scopes=("incluster", "public"),
    ),
    _p(
        "spa-records",
        "SPA",
        "Caracterización (registros)",
        "GET",
        "/records",
        "spa",
        "pages/records: listado de procedimientos. El API vive en /caracterizacion.",
        "200 HTML del SPA.",
        target="front",
    ),
    _p(
        "spa-management",
        "SPA",
        "Administración",
        "GET",
        "/management/institutions",
        "spa",
        "pages/management/institutions. El API equivalente es /instituciones.",
        "200 HTML del SPA.",
        target="front",
    ),
    _p(
        "spa-error",
        "SPA",
        "Página de error de auth",
        "GET",
        "/auth/error",
        "spa",
        "pages/auth/error. No debe cerrar la sesión sola.",
        "200 HTML del SPA.",
        target="front",
    ),
    _p(
        "adm-usuarios",
        "Administración",
        "Listar usuarios",
        "GET",
        "/usuarios",
        "jwt",
        "El front de userandprofile llama GET /usuarios con JWT + headers rut/oae/perfil.",
        "Sin token: 401 de flask-jwt. before_request de administración intenta evitar el 500.",
    ),
    _p(
        "adm-usuarios-post",
        "Administración",
        "Alta de usuario",
        "POST",
        "/usuarios",
        "jwt",
        "newuser: POST /usuarios con rut, DV, nombres, apellidos, correo, estado, perfil_id, oae_id.",
        "Sin JWT: 401. Con sesión y correo inválido: 400 Email(), no se crea el usuario.",
        json_body=USER_CREATE_BODY,
    ),
    _p(
        "adm-instituciones",
        "Administración",
        "Listar instituciones",
        "GET",
        "/instituciones",
        "jwt",
        "GET /instituciones. SecurityValidations en headers + jwt_required.",
        "401 sin token. 400 si hay query inválida con token.",
    ),
    _p(
        "adm-perfiles",
        "Administración",
        "Listar perfiles",
        "GET",
        "/perfiles",
        "jwt",
        "Catálogo de perfiles (admin=1, CTD=2, autoridad=3, editor=4, invitados 6/7).",
        "401 sin token.",
    ),
    _p(
        "adm-periodos",
        "Administración",
        "Listar periodos",
        "GET",
        "/periodos",
        "jwt",
        "pages/management/periods. El resto de módulos pregunta el periodo vigente a este API.",
        "401 sin token.",
    ),
    _p(
        "adm-periodos-post",
        "Administración",
        "Crear periodo",
        "POST",
        "/periodos",
        "jwt",
        "newperiod/ProcessesForm: POST /periodos con nombre, fechas ISO, transacciones, perfil_cierre, nivel_notificacion, excepcion.",
        "Sin JWT: 401. Con sesión y este body (fecha_fin < fecha_inicio): 400 de schema, no se crea el periodo.",
        json_body=PERIOD_CREATE_BODY,
    ),
    _p(
        "adm-estado-periodo",
        "Administración",
        "Estado del periodo",
        "GET",
        "/estado-periodo",
        "jwt",
        "Home: PeriodState consulta si la institución está dentro del periodo.",
        "401 sin token (jwt_required va primero). Con sesión y oae_id numérico: 200. oae_id=undefined con JWT es 400 de schema, no 401.",
        query="?oae_id={oae}&modulo=caracterizacion",
    ),
    _p(
        "adm-estado-cumplimiento",
        "Administración",
        "Estado de cumplimiento",
        "GET",
        "/estado-cumplimiento",
        "jwt",
        "Home / estadísticas de avance por OAE.",
        "401 sin token. Con sesión y oae_id numérico: 200. oae_id=undefined con JWT es 400 de schema.",
        query="?oae_id={oae}&modulo=caracterizacion",
    ),
    _p(
        "adm-grupos",
        "Administración",
        "Grupos",
        "GET",
        "/grupos",
        "jwt",
        "CRUD de grupos institucionales.",
        "401 sin token.",
    ),
    _p(
        "adm-carga-masiva",
        "Administración",
        "Pantalla carga masiva",
        "GET",
        "/carga-masiva",
        "jwt",
        "Descarga de plantillas y estado de cargas.",
        "401 sin token.",
    ),
    _p(
        "adm-plantilla-usuarios",
        "Administración",
        "Plantilla S3 de usuarios",
        "GET",
        "/carga-masiva/plantillas/usuarios",
        "jwt",
        "Presign de la plantilla xlsx de usuarios en S3 (prefijo plantillas/).",
        "401 sin token. Con token y sin IRSA sería 500 de boto3.",
    ),
    _p(
        "adm-plantilla-carac",
        "Administración",
        "Plantilla S3 de caracterización",
        "GET",
        "/carga-masiva/plantillas/caracterizacion",
        "jwt",
        "Presign de plantilla de procedimientos.",
        "401 sin token.",
    ),
    _p(
        "adm-carga-usuarios",
        "Administración",
        "Carga masiva de usuarios",
        "POST",
        "/carga-masiva/usuarios",
        "jwt",
        "postUploadUser: POST /carga-masiva/usuarios con {archivo}. ValidateBulkLoad exige .xlsx.",
        "Sin JWT: 401. Con sesión y smoke.txt: 400 de extensión, no encola.",
        json_body=BULK_USERS_BODY,
    ),
    _p(
        "adm-tareas",
        "Administración",
        "Tareas programadas",
        "GET",
        "/tareas-programadas/tareas",
        "jwt",
        "Cron de notificaciones / histórico. El worker administracion las ejecuta.",
        "401 sin token.",
    ),
    _p(
        "adm-notificacion",
        "Administración",
        "Listado envío notificación",
        "GET",
        "/envio_notificacion",
        "jwt",
        "Disparo de correos desde administración (EMAIL_* puede estar vacío en cert).",
        "401 sin token.",
    ),
    _p(
        "aud-registros",
        "Auditoría",
        "Listar registros de auditoría",
        "GET",
        "/auditoria/registros",
        "headers",
        "pages de auditoría. use_args(SecurityHeaders) exige rut, oae, perfil. El worker cola auditoria escribe aquí.",
        "422 UnprocessableEntity si faltan headers. Con sesión: regs_pagina obligatorio.",
        query="?regs_pagina=10",
    ),
    _p(
        "aud-detalle",
        "Auditoría",
        "Detalle de un registro",
        "GET",
        "/auditoria/registros/detalle",
        "headers",
        "GET con query registro_id + headers de seguridad.",
        "422 por headers o query. No HTML del SPA.",
    ),
    _p(
        "aud-filtros",
        "Auditoría",
        "Filtro por sección",
        "GET",
        "/auditoria/filtros/seccion",
        "headers",
        "Combos del front de auditoría.",
        "422 sin headers rut/oae/perfil.",
    ),
    _p(
        "car-listar",
        "Caracterización",
        "Listar procedimientos",
        "GET",
        "/caracterizacion",
        "headers",
        "pages/records → GET /caracterizacion. SecurityHeaders ANTES de jwt_required: 422 si faltan rut/oae/perfil.",
        "422 esperado. Si ves 500 con el mensaje de headers, el errorhandler del módulo lo envolvió.",
    ),
    _p(
        "car-filtro-pa",
        "Caracterización",
        "Filtro de procedimientos",
        "GET",
        "/caracterizacion/filtro-pa",
        "headers",
        "Filtros del listado de PA/TR/PT.",
        "422/401. No 405.",
    ),
    _p(
        "car-preguntas",
        "Caracterización",
        "Preguntas del formulario",
        "GET",
        "/caracterizacion/formulario/pregunta",
        "headers",
        "pages/records/form carga el cuestionario.",
        "422/401 sin credenciales.",
    ),
    _p(
        "car-verificar",
        "Caracterización",
        "Verificar registros",
        "GET",
        "/caracterizacion/verificar-registros",
        "headers",
        "Chequeo de existencia de PA antes de editar.",
        "422/401.",
    ),
    _p(
        "car-integracion-post",
        "Caracterización",
        "Integración RNT / trámites",
        "POST",
        "/integracion/tramites",
        "jwt",
        "Encola rnt_integracion en el worker caracterizacion. El verbo es POST, no GET.",
        "401/422/400. Un 405 significa que alguien pegó GET.",
        json_body={},
    ),
    _p(
        "car-superset-post",
        "Caracterización",
        "Job Superset",
        "POST",
        "/superset",
        "jwt",
        "Dispara un job y luego se consulta /superset/<id>/status. POST, no GET.",
        "401/422/400. GET a esta ruta es 405 y no dice nada del flujo.",
        json_body={},
    ),
    _p(
        "tx-datos",
        "Transacciones",
        "Totales de transacciones",
        "GET",
        "/transacciones/datos",
        "jwt",
        "Gráfico del home / transacciones. jwt_required + headers + query oae_id. El catch-all Exception del módulo convierte a veces el 401 en 500.",
        "401. Aviso si 500 con 'Missing Authorization Header'. Fallo si 500 de otra cosa o HTML del SPA.",
        query="?oae_id={oae}",
    ),
    _p(
        "tx-filtro",
        "Transacciones",
        "Filtro de instituciones",
        "GET",
        "/transacciones/filtro",
        "jwt",
        "Si el perfil es admin (1), invitado ministerial (7) o general (6) muestra el combo de OAEs.",
        "401 sin JWT. Query oae_id es obligatoria con sesión.",
        query="?oae_id={oae}",
    ),
    _p(
        "tx-archivo",
        "Transacciones",
        "¿Hay archivo de la OAE?",
        "GET",
        "/transacciones/archivo",
        "jwt",
        "Comprueba xlsx de la institución en S3 (prefijo transacciones/).",
        "401 sin JWT.",
        query="?oae_id={oae}",
    ),
    _p(
        "tx-template",
        "Transacciones",
        "Plantilla de transacción",
        "GET",
        "/transacciones/descargas/template_transaccion",
        "jwt",
        "Presign de descarga de plantilla.",
        "401 sin JWT.",
        query="?oae_id={oae}",
    ),
    _p(
        "tx-uploadurl",
        "Transacciones",
        "URL de carga a S3",
        "GET",
        "/transacciones/uploadurl",
        "jwt",
        "Presign PUT a S3. El front sube el xlsx y después pega /transacciones/validacion.",
        "401 sin JWT.",
    ),
    _p(
        "tx-validacion",
        "Transacciones",
        "Validar xlsx subido",
        "GET",
        "/transacciones/validacion",
        "jwt",
        "Valida tipos/columnas del archivo ya en S3.",
        "401 sin JWT.",
    ),
    _p(
        "cnt-documentos",
        "Contenidos y ayuda",
        "Documentos / recursos",
        "GET",
        "/contenidos/documentos",
        "perm",
        "pages/resources y management/contents. url_preview=/contenidos/archivo/<id> (same-origin). url_file puede ser presign de bucket-cpat-cert; no prod.",
        "401/403 de check_permission o JWT. Con sesión, url_file de prod/devel es fallo.",
    ),
    _p(
        "cnt-ayuda",
        "Contenidos y ayuda",
        "Documentos de ayuda",
        "GET",
        "/contenidos/ayuda",
        "perm",
        "Manuales internos de contenidos.",
        "401/403.",
    ),
    _p(
        "cnt-notif",
        "Contenidos y ayuda",
        "Plantillas de notificación",
        "GET",
        "/contenidos/notificaciones",
        "perm",
        "management/contents → notificaciones.",
        "401/403.",
    ),
    _p(
        "cnt-diagnostico",
        "Contenidos y ayuda",
        "Diagnóstico / brechas",
        "GET",
        "/contenidos/diagnostico",
        "perm",
        "Recomendaciones del diagnóstico.",
        "401/403.",
    ),
    _p(
        "cnt-faq",
        "Contenidos y ayuda",
        "Preguntas frecuentes",
        "GET",
        "/ayuda/preguntas_frecuentes",
        "perm",
        "Home FAQ. @check_permission(READ_ALL).",
        "403/401. Un 200 público vacío puede ser válido si el decorador no cubre GET; entonces hay que mirar el cuerpo.",
    ),
    _p(
        "cnt-manuales",
        "Contenidos y ayuda",
        "Manuales",
        "GET",
        "/ayuda/manuales",
        "perm",
        "pages/help.",
        "401/403/200 según el decorador.",
    ),
    _p(
        "cnt-mesa",
        "Contenidos y ayuda",
        "Mesa de ayuda",
        "GET",
        "/ayuda/mesa_ayuda",
        "perm",
        "Contacto de mesa de ayuda.",
        "401/403/200.",
    ),
    _p(
        "rep-lista-puerta",
        "Reportes",
        "Listar reportes (sin JWT)",
        "GET",
        "/reports",
        "public_legacy",
        "ReportList.get no exige JWT. El listado puede ser público. /reports está en el Ingress del API.",
        "200 JSON es el legado. Aviso: no se cerró en el monolito. HTML Nuxt = Ingress mal.",
    ),
    _p(
        "rep-stats",
        "Reportes",
        "Estadísticas (sin headers)",
        "GET",
        "/reports/statistics",
        "headers",
        "StatisticDetail exige UserScopeHeaders. Home Statistics pega esto con sesión.",
        "422 sin rut/oae/perfil. No es 401 de JWT.",
    ),
    _p(
        "rep-detalle",
        "Reportes",
        "Detalle de un reporte",
        "GET",
        "/reports/1",
        "headers",
        "UserScopeHeaders. Sin rut/oae/perfil: 422.",
        "422 sin headers.",
    ),
    _p(
        "rep-content",
        "Reportes",
        "Encolar archivo de reporte (GET)",
        "GET",
        "/reports/1/content",
        "gap_write",
        "GET encola un job RQ. El código no exige JWT. Un 202 sin sesión es un agujero.",
        "401/403 cerrado. 202/200 = se encoló sin sesión.",
    ),
    _p(
        "rep-job",
        "Reportes",
        "Estado de job RQ",
        "GET",
        "/reports/jobs/00000000-0000-0000-0000-000000000000",
        "public_legacy",
        "Consulta de job sin JWT. Si no existe suele 200 {status:error}.",
        "200 con error de job, o 404. No debe ser SPA.",
    ),
    _p(
        "cnt-doc-post",
        "Contenidos y ayuda",
        "Alta de documento",
        "POST",
        "/contenidos/documentos",
        "gap_write",
        "newcontent: POST /contenidos/documentos (Documento: title, doc_description, publication_date, document_size_mb).",
        "Sin JWT: 401/403 cerrado o 400 de schema. publication_date vacío no inserta.",
        json_body=DOC_POST_BODY,
    ),
    _p(
        "cnt-faq-post",
        "Contenidos y ayuda",
        "Alta de FAQ",
        "POST",
        "/ayuda/preguntas_frecuentes",
        "gap_write",
        "help/form/add: POST /ayuda/preguntas_frecuentes (FaqSchema question 3–255, answer 3–1300).",
        "Sin JWT: 401/403 cerrado o 400. question='x' no inserta.",
        json_body=FAQ_POST_BODY,
    ),
    _p(
        "auth-refresh-legacy",
        "Auth y ClaveÚnica",
        "POST /refresh (módulo autenticacion)",
        "POST",
        "/refresh",
        "json401",
        "jwt_required(refresh=True). Un access token no alcanza. El smoke de sesión minta un refresh JWT para «Refresh del JWT de prueba».",
        "401 con access token (no es refresh).",
        json_body={},
        scopes=("incluster",),
    ),
    _p(
        "adm-proceso",
        "Administración",
        "PATCH proceso periodo/OAE",
        "PATCH",
        "/proceso/periodos/1/oaes/1",
        "jwt",
        "pages/management/periods: patchPeriodService.",
        "401 sin JWT.",
        json_body={},
    ),
    _p(
        "tx-delete",
        "Transacciones",
        "Borrar archivo de transacción",
        "DELETE",
        "/transacciones/archivo",
        "jwt",
        "DELETE con JWT + headers + oae_id. before_request de transacciones.",
        "401 sin JWT.",
        query="?oae_id=1",
    ),
)

# Flujos con sesión. El smoke emite un JWT con el mismo secret que el API
# (usuario de prueba SMOKE_RUT). Aquí 200 sí significa que el negocio opera.
SESSION_PROBES: tuple[Probe, ...] = (
    _p(
        "ses-whoami",
        "Sesión · el negocio opera",
        "Usuario de prueba (ficha)",
        "GET",
        "/usuarios/{rut}",
        "session200",
        "Tras login el SPA pide la ficha del RUT. roles[].oae_id alimenta el resto de pantallas.",
        "200 JSON con rut y roles. Si 401, el JWT de prueba no coincide con JWT_SECRET_KEY.",
        scopes=("incluster",),
    ),
    _p(
        "ses-usuarios",
        "Sesión · el negocio opera",
        "Listado de usuarios (gestión)",
        "GET",
        "/usuarios",
        "session200",
        "management/userandprofile: GET /usuarios con Bearer + rut/oae/perfil.",
        "200 JSON con Items.",
        scopes=("incluster",),
        current_path="/management",
    ),
    _p(
        "ses-instituciones",
        "Sesión · el negocio opera",
        "Instituciones (gestión)",
        "GET",
        "/instituciones",
        "session200",
        "pages/management/institutions → UserTable pega /instituciones.",
        "200 JSON. Es el listado que ve el admin.",
        scopes=("incluster",),
        current_path="/management",
    ),
    _p(
        "ses-perfiles",
        "Sesión · el negocio opera",
        "Perfiles",
        "GET",
        "/perfiles",
        "session200",
        "Combo de perfiles en alta de usuario.",
        "200 JSON.",
        scopes=("incluster",),
        current_path="/management",
    ),
    _p(
        "ses-periodos",
        "Sesión · el negocio opera",
        "Periodos (gestión)",
        "GET",
        "/periodos",
        "session200",
        "pages/management/periods.",
        "200 JSON con periodos vigentes/históricos.",
        scopes=("incluster",),
        current_path="/management",
    ),
    _p(
        "ses-estado-periodo",
        "Sesión · home del SPA",
        "Estado del periodo (home)",
        "GET",
        "/estado-periodo",
        "session200",
        "pages/home y HeaderUser llaman getPeriodsStatusService → GET /estado-periodo?oae_id=&modulo=caracterizacion. No desde /auth/profile (ahí aún no hay oae).",
        "200 JSON. Si falla, el home no pinta PeriodState. oae_id=undefined con JWT es 400 (fila ses-estado-periodo-oae-undefined).",
        query="?oae_id={oae}&modulo=caracterizacion",
        scopes=("incluster",),
    ),
    _p(
        "ses-estado-periodo-oae-undefined",
        "Sesión · home del SPA",
        "estado-periodo rechaza oae_id=undefined",
        "GET",
        "/estado-periodo",
        "flask400",
        "El picker /auth/profile no debe pegarle al API: HeaderUser monta default layout antes de elegir OAE. El SPA no interpola undefined.",
        "Con JWT: 400 de ValidatePeriodStatus (oae_id Int). Sin Bearer es 401 (captura al abrir la URL como documento).",
        query="?oae_id=undefined&modulo=caracterizacion",
        scopes=("incluster",),
    ),
    _p(
        "ses-grupos",
        "Sesión · home del SPA",
        "Equipo de trabajo (home)",
        "GET",
        "/grupos",
        "session200",
        "pages/home llama getTeamService → GET /grupos.",
        "200 JSON. Items = equipo de la OAE.",
        scopes=("incluster",),
    ),
    _p(
        "ses-caracterizacion",
        "Sesión · registros del SPA",
        "Listar procedimientos",
        "GET",
        "/caracterizacion/{oae}",
        "session200",
        "pages/records → GET /caracterizacion/{oae} (getRecords.service).",
        "200 JSON. Es el tablero de PA/TR/PT.",
        scopes=("incluster",),
        current_path="/records",
    ),
    _p(
        "ses-filtro-pa",
        "Sesión · registros del SPA",
        "Filtro de instituciones en registros",
        "GET",
        "/caracterizacion/filtro-pa",
        "session200",
        "getRecordsOAE() → GET /caracterizacion/filtro-pa.",
        "200 JSON para el combo de OAE del listado.",
        scopes=("incluster",),
        current_path="/records",
    ),
    _p(
        "ses-ayuda-11",
        "Sesión · registros del SPA",
        "Texto de ayuda de registros",
        "GET",
        "/contenidos/ayuda/11",
        "session200",
        "pages/records hace useFetch /contenidos/ayuda/11.",
        "200 JSON o 404 si el doc 11 no está en cert (aviso de contenido, no de borde).",
        scopes=("incluster",),
        current_path="/records",
    ),
    _p(
        "ses-auditoria",
        "Sesión · el negocio opera",
        "Registros de auditoría",
        "GET",
        "/auditoria/registros",
        "session200",
        "Pantalla de auditoría. Headers rut/oae/perfil + JWT. regs_pagina es obligatorio.",
        "200 JSON (puede ser lista vacía).",
        query="?regs_pagina=10",
        scopes=("incluster",),
        current_path="/management",
    ),
    _p(
        "ses-tx-datos",
        "Sesión · el negocio opera",
        "Totales de transacciones",
        "GET",
        "/transacciones/datos",
        "session200",
        "Gráfico de transacciones. GET /transacciones/datos?oae_id=.",
        "200 JSON. Un 500 aquí con sesión es un bug real, no un 401 envuelto.",
        query="?oae_id={oae}",
        scopes=("incluster",),
        current_path="/transactions",
    ),
    _p(
        "ses-tx-filtro",
        "Sesión · el negocio opera",
        "Filtro de transacciones",
        "GET",
        "/transacciones/filtro",
        "session200",
        "Combo de instituciones si el perfil es 1, 6 o 7.",
        "200 JSON.",
        query="?oae_id={oae}",
        scopes=("incluster",),
        current_path="/transactions",
    ),
    _p(
        "ses-documentos",
        "Sesión · recursos del SPA",
        "Documentos / recursos",
        "GET",
        "/contenidos/documentos",
        "session200",
        "pages/resources y management/contents. url_preview same-origin; url_file de bucket-cpat-cert, no contenidos.cpat.gob.cl.",
        "200 JSON. Si url_file apunta a S3 de prod/devel, fallo: el dump no se reescribió al bucket de cert.",
        scopes=("incluster",),
        current_path="/resources",
    ),
    _p(
        "ses-faq",
        "Sesión · el negocio opera",
        "Preguntas frecuentes API",
        "GET",
        "/ayuda/preguntas_frecuentes",
        "session200",
        "El home estático no las usa todas; la gestión de ayuda sí.",
        "200 JSON o 403 si check_permission niega al perfil de prueba.",
        scopes=("incluster",),
        current_path="/management",
    ),
    _p(
        "ses-reports",
        "Sesión · el negocio opera",
        "Listar reportes",
        "GET",
        "/reports",
        "session200",
        "API /reports (Ingress order 20). No es la página Vue.",
        "200 JSON.",
        scopes=("incluster",),
        current_path="/reports",
    ),
    _p(
        "ses-refresh",
        "Sesión · el negocio opera",
        "Refresh del JWT de prueba",
        "POST",
        "/refresh",
        "session200",
        "Módulo autenticacion: Authorization Bearer <refresh JWT>. Respuesta {access_token}.",
        "200 {access_token: ...}.",
        json_body={},
        scopes=("incluster",),
    ),
    _p(
        "ses-estado-cumplimiento",
        "Sesión · home del SPA",
        "Estado de cumplimiento",
        "GET",
        "/estado-cumplimiento",
        "session200",
        "Home / estadísticas de avance. El SPA pide GET /estado-cumplimiento?oae_id=&modulo=caracterizacion.",
        "200 JSON con la OAE de la sesión.",
        query="?oae_id={oae}&modulo=caracterizacion",
        scopes=("incluster",),
    ),
    _p(
        "ses-estado-cumplimiento-oae-undefined",
        "Sesión · home del SPA",
        "estado-cumplimiento rechaza oae_id=undefined",
        "GET",
        "/estado-cumplimiento",
        "flask400",
        "Mismo contrato que estado-periodo. StatsGeneral/Welcome no deben pegar oae_id=undefined.",
        "Con JWT: 400 de ValidateComplianceStatus. El SPA no interpola undefined.",
        query="?oae_id=undefined&modulo=caracterizacion",
        scopes=("incluster",),
    ),
    _p(
        "ses-carga-masiva",
        "Sesión · el negocio opera",
        "Carga masiva",
        "GET",
        "/carga-masiva",
        "session200",
        "Pantalla de plantillas y estado de cargas.",
        "200 JSON.",
        scopes=("incluster",),
        current_path="/management",
    ),
    _p(
        "ses-plantilla-usuarios",
        "Sesión · el negocio opera",
        "Plantilla S3 usuarios",
        "GET",
        "/carga-masiva/plantillas/usuarios",
        "session200",
        "Presign S3. Prueba IRSA + JWT a la vez.",
        "200 con URL o JSON de plantilla.",
        scopes=("incluster",),
        current_path="/management",
    ),
    _p(
        "ses-tareas",
        "Sesión · el negocio opera",
        "Tareas programadas",
        "GET",
        "/tareas-programadas/tareas",
        "session200",
        "Cron de notificaciones. Worker administracion.",
        "200 JSON.",
        scopes=("incluster",),
        current_path="/management",
    ),
    _p(
        "ses-preguntas",
        "Sesión · registros del SPA",
        "Preguntas del formulario PA",
        "GET",
        "/caracterizacion/formulario/pregunta",
        "session200",
        "Plantilla del cuestionario (sin PA). El SPA pide /pregunta/{id} después de las respuestas.",
        "200 JSON de preguntas (banco completo si no hay PA).",
        scopes=("incluster",),
        current_path="/records",
    ),
    _p(
        "ses-respuesta",
        "Sesión · registros del SPA",
        "Respuestas del formulario PA",
        "GET",
        "/caracterizacion/formulario/respuesta/1",
        "session200",
        "pages/records/form llama GET .../respuesta/{id} antes del esquema. Sin filas es 200 [].",
        "200 JSON (lista, posiblemente vacía). Un 404 deja el formulario en blanco.",
        scopes=("incluster",),
        current_path="/records",
    ),
    _p(
        "ses-tx-archivo",
        "Sesión · el negocio opera",
        "Archivo de transacción de la OAE",
        "GET",
        "/transacciones/archivo",
        "session200",
        "¿Hay xlsx de la institución en S3?",
        "200 JSON. 404 de archivo es negocio, no borde.",
        query="?oae_id={oae}",
        scopes=("incluster",),
        current_path="/transactions",
    ),
    _p(
        "ses-aud-filtros",
        "Sesión · el negocio opera",
        "Filtros de auditoría",
        "GET",
        "/auditoria/filtros/seccion",
        "session200",
        "Combos de la pantalla de auditoría.",
        "200 JSON.",
        scopes=("incluster",),
        current_path="/management",
    ),
    _p(
        "ses-notif",
        "Sesión · recursos del SPA",
        "Plantillas de notificación",
        "GET",
        "/contenidos/notificaciones",
        "session200",
        "management/contents → notificaciones.",
        "200 JSON o 403 de política.",
        scopes=("incluster",),
        current_path="/management",
    ),
    _p(
        "ses-diagnostico",
        "Sesión · recursos del SPA",
        "Diagnóstico / brechas",
        "GET",
        "/contenidos/diagnostico",
        "session200",
        "Recomendaciones del diagnóstico.",
        "200 JSON o 403 de política.",
        scopes=("incluster",),
        current_path="/management",
    ),
    _p(
        "ses-stats",
        "Sesión · el negocio opera",
        "Estadísticas",
        "GET",
        "/reports/statistics",
        "session200",
        "Home Statistics. Worker reporte.",
        "200 JSON.",
        scopes=("incluster",),
    ),
)


# Guía corta: lo mínimo para afirmar “se puede probar”.
# El paso 3 firma el JWT de prueba. El token no se imprime en el HTML público.
TUTORIAL_STEPS: tuple[dict, ...] = (
    {
        "id": "salud-health",
        "n": 1,
        "title": "¿Responde el API?",
        "do": "Sin login. Si /health no es 200, el resto no cuenta.",
        "ok": "200 y {\"status\":\"ok\",\"app\":\"cpat-api\"}.",
    },
    {
        "id": "spa-home",
        "n": 2,
        "title": "¿Pinta el front?",
        "do": "El HTML del Nuxt es público. Todavía no hay sesión de negocio.",
        "ok": "200 HTML con __nuxt. Si ves JSON de Flask, el Ingress del API se comió /.",
    },
    {
        "id": "ses-whoami",
        "n": 3,
        "title": "Crear sesión de prueba",
        "do": "El pod firma un JWT Flask (mismo secret que Gunicorn) para el RUT 44444444, perfil admin. Es el mismo tipo de token que deja GET /oauth → /callback/claveunica después de ClaveÚnica, sin pasar por OAuth. El valor del token no se muestra: esta página es pública.",
        "ok": "200 JSON con rut y roles. Ahí sale la institución (oae) que usan los pasos siguientes.",
    },
    {
        "id": "ses-estado-periodo",
        "n": 4,
        "title": "Home: estado del periodo",
        "do": "La misma llamada que pages/home (no /auth/profile). Lleva Bearer + rut/oae/perfil y ?oae_id= numérico &modulo=caracterizacion.",
        "ok": "200 JSON. Si 401, la sesión del paso 3 no vale. Si 400, oae_id no era un entero (p.ej. undefined).",
    },
    {
        "id": "ses-usuarios",
        "n": 5,
        "title": "Gestión: listar usuarios",
        "do": "Prueba que el JWT entra a administración de verdad.",
        "ok": "200 JSON con Items.",
    },
    {
        "id": "ses-tx-datos",
        "n": 6,
        "title": "Transacciones de la institución",
        "do": "GET /transacciones/datos?oae_id= de la sesión.",
        "ok": "200 JSON (datasets/labels). Un 500 aquí es bug de negocio, no de puerta.",
    },
    {
        "id": "ses-reports",
        "n": 7,
        "title": "Listar reportes",
        "do": "/reports es API (Ingress 20), no la página Vue.",
        "ok": "200 JSON.",
    },
    {
        "id": "ses-refresh",
        "n": 8,
        "title": "Reemitir el JWT",
        "do": "POST /refresh con un refresh JWT (mismo secret). El módulo autenticacion exige type=refresh.",
        "ok": "200 {access_token: …}. El nuevo valor tampoco se imprime.",
    },
)


def tutorial_probe_ids() -> tuple[str, ...]:
    return tuple(step["id"] for step in TUTORIAL_STEPS)


def probes_for(scope: str) -> list[Probe]:
    return [p for p in HTTP_PROBES if scope in p.scopes]


def all_probes() -> tuple[Probe, ...]:
    return HTTP_PROBES + SESSION_PROBES


def probe_by_id(probe_id: str) -> Probe | None:
    for probe in all_probes():
        if probe.id == probe_id:
            return probe
    return None


def tab_for(probe_or_row) -> str:
    """Pestaña del panel: misma regla para el catálogo y para pintar filas."""
    if hasattr(probe_or_row, "kind"):
        kind = probe_or_row.kind or ""
        group = (probe_or_row.group or "").lower()
        pid = (probe_or_row.id or "").lower()
    else:
        kind = (probe_or_row or {}).get("kind") or ""
        group = ((probe_or_row or {}).get("group") or "").lower()
        pid = ((probe_or_row or {}).get("id") or "").lower()
    if (
        pid.startswith("infra")
        or "redis" in group
        or group.startswith("s3")
        or "identidad" in group
        or "workers" in group
    ):
        return "infra"
    if kind == "session200" or pid.startswith("ses-") or group.startswith("sesión") or group.startswith("sesion"):
        return "negocio"
    return "puerta"


def norm_tab_scope(scope: str | None) -> str:
    s = (scope or "all").strip().lower().replace("sesión", "sesion")
    if s in ("", "run"):
        return "all"
    return s


def row_in_tab_scope(row: dict | None, scope: str | None) -> bool:
    """Si la fila cuenta en la barra de esa pestaña. Guía reusa ids de Puerta/Negocio."""
    scope = norm_tab_scope(scope)
    if scope == "all":
        return True
    pid = (row or {}).get("id") or ""
    if scope == "guia":
        return pid in tutorial_probe_ids()
    if scope == "sesion":
        return pid == "ses-whoami"
    return tab_for(row) == scope



def is_spa_html(body: bytes) -> bool:
    head = body[:400].lstrip().lower()
    if not (head.startswith(b"<!doctype html") or head.startswith(b"<html")):
        return False
    text = body[:2500].lower()
    return (
        b"__nuxt" in text
        or b"nuxt" in text
        or b"window.__" in text
        or b"id=\"__nuxt\"" in text
        or b"data-n-head" in text
    )


def is_swagger(body: bytes) -> bool:
    text = body[:4000].lower()
    return b"swagger" in text or b"openapi" in text


def _has_auth_marker(body: bytes) -> bool:
    text = body.decode("utf-8", "replace").lower()
    return any(m in text for m in AUTH_MARKERS)


def auth_meta(probe: Probe) -> dict:
    if probe.auth:
        public = True if probe.public is True else False if probe.public is False else probe.kind in {
            "ok200",
            "spa",
            "swagger",
            "json400",
            "cert_off",
            "redirect",
        }
        return {
            "auth": probe.auth,
            "public": public,
            "bypass": probe.bypass or ("No aplica." if public else "No. Sin credencial válida la ruta debe rechazar."),
        }
    kind = probe.kind
    table = {
        "ok200": (
            "Ninguna. Pública.",
            True,
            "No hay auth que saltar. Si pide JWT, el pod no está Ready o FORCE_HTTPS redirige.",
        ),
        "swagger": (
            "Ninguna. Pública (documentación).",
            True,
            "Pública a propósito. No es un agujero de negocio.",
        ),
        "spa": (
            "Ninguna en el HTTP. La app Vue pide JWT después.",
            True,
            "El HTML es público. Las llamadas XHR del SPA no lo son.",
        ),
        "json400": (
            "No aplica (validación de body). Login/refresh no se 'saltan': sin code/state o token responden 400.",
            True,
            "No hay bypass: un 200 aquí sería login abierto.",
        ),
        "json403": (
            "Token o headers. Debe rechazar basura.",
            False,
            "No se bypasea. 200 con token basura es agujero.",
        ),
        "json401": (
            "JWT de access. Esta ruta legado pide refresh token (jwt_required refresh=True).",
            False,
            "No se bypasea. 401 con access es el contrato. El SPA no usa POST /auth/refresh.",
        ),
        "cert_off": (
            "Apagada en cert (/auth/local).",
            False,
            "No se bypasea: 404. Un 200 en cert emite JWT sin ClaveÚnica.",
        ),
        "redirect": (
            "Redirige a ClaveÚnica. No entrega datos.",
            True,
            "Solo arranca OAuth. No entrega sesión.",
        ),
        "flask400": (
            "Ruta Flask (callback de ClaveÚnica u otras). Sin state en Redis es 400.",
            False,
            "En público /callback/claveunica debe ser Flask, no el SPA.",
        ),
        "jwt": (
            "JWT Bearer (flask-jwt). El front además manda rut, oae, perfil.",
            False,
            "No se bypasea. Sin Authorization: 401. Un 200 sin JWT es agujero.",
        ),
        "headers": (
            "Headers rut + oae + perfil (webargs) y casi siempre JWT.",
            False,
            "No se bypasea. Sin headers: 422. No alcanza con 'adivinar' el path.",
        ),
        "perm": (
            "check_permission y/o JWT.",
            False,
            "No se bypasea. 403 es el control actuando. 200 sin JWT hay que mirar el cuerpo.",
        ),
        "session200": (
            "Sesión emulada: JWT firmado con JWT_SECRET_KEY + headers rut/oae/perfil (igual que el SPA).",
            False,
            "No se bypasea. Esta prueba es la que demuestra que el flujo opera. El token no se imprime.",
        ),
        "public_legacy": (
            "El código no exige JWT (legado del módulo).",
            True,
            "Sí es pegable sin sesión. El monolito no cerró este path. Tratarlo como aviso, no como éxito de negocio.",
        ),
        "gap_write": (
            "Debería exigir JWT. El handler legado a veces no lo tiene.",
            False,
            "Si responde 2xx o 422 de body sin 401, se puede escribir sin sesión. No es bypass intencional.",
        ),
    }
    auth, public, bypass = table.get(
        kind,
        ("Revisar el módulo.", False, "Sin sesión no se da por bueno el negocio."),
    )
    return {"auth": auth, "public": public, "bypass": bypass}


def evaluate(
    probe: Probe,
    status: int,
    ctype: str,
    body: bytes,
    authed: bool = False,
    headers: dict | None = None,
) -> dict:
    spa = is_spa_html(body)
    snippet = body[:1500].decode("utf-8", "replace")
    base = {
        "id": probe.id,
        "group": probe.group,
        "title": probe.title,
        "flow": probe.flow,
        "why": probe.why,
        "method": probe.method,
        "path": probe.path,
        "status": status,
        "content_type": (ctype or "").split(";")[0],
        "body": snippet,
        "kind": probe.kind,
        "target": probe.target,
        **auth_meta(probe),
        "missing_fields": missing_required_fields(
            body[:8000].decode("utf-8", "replace"),
            probe.json_body,
        ),
        "request_body": probe.json_body,
    }
    if probe.kind != "spa" and spa:
        return {
            **base,
            "ok": False,
            "warn": False,
            "verdict": "El HTML del SPA llegó a una ruta de API. Revisa group.order del Ingress.",
        }
    kind = probe.kind
    if kind == "ok200":
        ok = status == 200
        return {**base, "ok": ok, "warn": False, "verdict": "JSON de salud" if ok else f"status {status}, se esperaba 200"}
    if kind == "spa":
        ok = status == 200 and spa
        return {
            **base,
            "ok": ok,
            "warn": False,
            "verdict": "SPA" if ok else f"status {status} type={ctype} (no parece Nuxt)",
        }
    if kind == "swagger":
        from backend.swagger_policy import csp_allows_swagger_ui

        if status == 404:
            return {
                **base,
                "ok": False,
                "warn": False,
                "verdict": "404 en /docs: imagen anterior (UI en /docs-spec/docs). Tras el deploy debe ser 200.",
            }
        ok = status == 200 and is_swagger(body) and not spa
        if not ok:
            return {**base, "ok": False, "warn": False, "verdict": "no es swagger-ui"}
        csp = ""
        for key, val in (headers or {}).items():
            if str(key).lower() == "content-security-policy":
                csp = val
                break
        csp_ok, csp_why = csp_allows_swagger_ui(csp)
        if not csp_ok:
            return {
                **base,
                "ok": False,
                "warn": False,
                "verdict": csp_why,
            }
        return {**base, "ok": True, "warn": False, "verdict": "Swagger UI (CSP admite el CDN)"}
    if kind == "json400":
        ok = status in {400, 415}
        return {**base, "ok": ok, "warn": False, "verdict": "validación de body" if ok else f"status {status}"}
    if kind == "json403":
        ok = status == 403
        return {**base, "ok": ok, "warn": False, "verdict": "rechazo esperado" if ok else f"status {status}"}
    if kind == "json401":
        ok = status == 401
        return {
            **base,
            "ok": ok,
            "warn": False,
            "verdict": "401 esperado (access no es refresh; el SPA usa /auth/refresh)" if ok else f"status {status}",
        }
    if kind == "cert_off":
        ok = status == 404
        return {
            **base,
            "ok": ok,
            "warn": False,
            "verdict": "apagado en cert" if ok else f"status {status} — en cert debe ser 404",
        }
    if kind == "redirect":
        ok = status in {301, 302, 303, 307, 308}
        warn = status >= 500
        return {
            **base,
            "ok": ok or warn,
            "warn": warn and not ok,
            "verdict": "redirect a ClaveÚnica" if ok else f"status {status}",
        }
    if kind == "flask400":
        ok = status in {400, 422} and not spa
        return {**base, "ok": ok, "warn": False, "verdict": "Flask (no SPA)" if ok else f"status {status}"}
    if kind == "session200":
        if spa:
            return {**base, "ok": False, "warn": False, "verdict": "SPA en ruta de API"}
        if status == 200:
            return {**base, "ok": True, "warn": False, "verdict": "200 con sesión · el flujo opera"}
        if status == 404 and "ayuda" in probe.path:
            return {
                **base,
                "ok": True,
                "warn": True,
                "verdict": "404 de contenido (el doc no está en cert). La ruta y la sesión sí respondieron.",
            }
        if status == 403:
            return {
                **base,
                "ok": False,
                "warn": False,
                "verdict": "403 con sesión: institución o perfil no alcanzan. Se esperaba 200.",
            }
        return {
            **base,
            "ok": False,
            "warn": False,
            "verdict": f"con JWT de prueba status={status} (se esperaba 200 de negocio)",
        }
    if authed and kind in {"jwt", "headers", "perm", "gap_write", "public_legacy"}:
        if spa:
            return {**base, "ok": False, "warn": False, "verdict": "SPA en ruta de API"}
        write = probe.method in {"POST", "PUT", "PATCH", "DELETE"}
        snippet_l = snippet.lower()
        if write:
            if status == 200:
                return {
                    **base,
                    "ok": False,
                    "warn": False,
                    "verdict": "200 en escritura: el smoke no debe crear/mutar el recurso",
                }
            if status == 401:
                return {
                    **base,
                    "ok": False,
                    "warn": False,
                    "verdict": "401 con Bearer: el token no viajó al API",
                }
            if status in {400, 415, 422}:
                missing = base.get("missing_fields") or []
                if missing:
                    listed = ", ".join(missing)
                    return {
                        **base,
                        "ok": False,
                        "warn": False,
                        "missing_fields": missing,
                        "verdict": (
                            f"Faltan campos: {listed}. "
                            "Edita el JSON de esta fila y vuelve a Probar."
                        ),
                    }
                return {
                    **base,
                    "ok": True,
                    "warn": False,
                    "verdict": "sesión llegó · validación de schema (no se escribe)",
                }
            if status in {403, 409}:
                return {
                    **base,
                    "ok": True,
                    "warn": False,
                    "verdict": "sesión llegó · rechazo de negocio (no se escribe)",
                }
            return {
                **base,
                "ok": False,
                "warn": False,
                "verdict": f"{status} con sesión en escritura",
            }
        if status == 200:
            return {**base, "ok": True, "warn": False, "verdict": "200 con sesión · el flujo opera"}
        return {
            **base,
            "ok": False,
            "warn": False,
            "verdict": f"{status} con sesión (se esperaba 200)",
        }
    if kind == "public_legacy":
        if spa:
            return {**base, "ok": False, "warn": False, "verdict": "SPA en ruta de API"}
        if status == 200:
            return {
                **base,
                "ok": True,
                "warn": True,
                "verdict": "200 sin JWT: legado público. El refactor no cerró este GET.",
            }
        if status in {401, 403, 422, 404}:
            return {**base, "ok": True, "warn": False, "verdict": _label(status, kind) if status != 404 else "no hay recurso"}
        return {**base, "ok": False, "warn": False, "verdict": f"status {status}"}
    if kind == "gap_write":
        if spa:
            return {**base, "ok": False, "warn": False, "verdict": "SPA en ruta de API"}
        if status in {401, 403}:
            return {**base, "ok": True, "warn": False, "verdict": "escritura cerrada (pide sesión)"}
        if status in {200, 201, 202}:
            return {
                **base,
                "ok": False,
                "warn": False,
                "verdict": f"{status} sin JWT: se aceptó una escritura/encolado anónimo.",
            }
        if status in {400, 404, 405, 415, 422}:
            return {
                **base,
                "ok": True,
                "warn": True,
                "verdict": f"{status} de validación/método, no de auth. El handler no exigió JWT.",
            }
        return {**base, "ok": False, "warn": False, "verdict": f"status {status}"}
    if kind in {"jwt", "headers", "perm"}:
        expected = {401, 403} if kind != "headers" else {401, 403, 422}
        if kind == "perm":
            expected = {401, 403, 422}
        if status in expected:
            return {**base, "ok": True, "warn": False, "verdict": _label(status, kind)}
        if status == 200 and kind == "perm":
            return {
                **base,
                "ok": True,
                "warn": True,
                "verdict": "200 sin JWT: el recurso es público o el decorador no cubre este GET. Revisa el cuerpo.",
            }
        if status >= 500 and _has_auth_marker(body):
            return {
                **base,
                "ok": True,
                "warn": True,
                "verdict": (
                    f"{status} con mensaje de auth: el errorhandler del módulo envolvió el 401/422. "
                    "La ruta existe; el status no es el de flask-jwt."
                ),
            }
        return {
            **base,
            "ok": False,
            "warn": False,
            "verdict": f"status {status} no encaja con {sorted(expected)}",
        }
    return {**base, "ok": False, "warn": False, "verdict": f"kind desconocido {kind}"}


def _label(status: int, kind: str) -> str:
    return {
        401: "candado OK · 401 (esta fila no envía el token)",
        403: "permiso / verify",
        422: "faltan headers rut / oae / perfil (webargs)",
    }.get(status, kind)


def advice_for(*, probe: Probe | None, status: int, authed: bool, row: dict) -> dict:
    """Qué pasó, por qué, y qué cambiar para llegar al status bueno (200 en negocio)."""
    kind = (probe.kind if probe else row.get("kind")) or ""
    path = (probe.path if probe else row.get("path")) or ""
    pid = (probe.id if probe else row.get("id")) or ""
    body = (row.get("body") or row.get("detail") or "")[:2500]
    text = str(body).lower()
    ok = bool(row.get("ok"))
    warn = bool(row.get("warn"))
    method = (probe.method if probe else row.get("method")) or "GET"
    verdict = str(row.get("verdict") or "")
    if "url_preview" in verdict or "same-origin" in verdict:
        return {
            "fundamento": (
                "GET /contenidos/documentos no trae url_preview. vue-pdf hacía fetch al bucket "
                "y el browser bloqueaba CORS / S3 400."
            ),
            "fix": (
                "El listado debe incluir url_preview=/contenidos/archivo/<id>. "
                "El SPA carga el blob con axios (Bearer). CORS en 4_s3 queda para PUT de subida."
            ),
        }

    contract = {
        "ok200": "200 JSON de salud",
        "spa": "200 HTML del SPA",
        "swagger": "200 swagger-ui",
        "json400": "400/415 de validación",
        "json403": "403 de rechazo",
        "json401": "401 (access no es refresh)",
        "cert_off": "404 (apagado en cert)",
        "redirect": "302 a ClaveÚnica",
        "flask400": "400 Flask (no HTML del SPA)",
        "gap_write": "401/403 (escritura cerrada)",
        "jwt": "401 sin JWT (candado) o 400 de schema con sesión en escrituras",
        "headers": "401/422 sin JWT o sin rut/oae/perfil",
        "perm": "401/403 sin permiso",
        "session200": "200 con JWT de prueba",
    }.get(kind)

    if ok and not warn:
        if status == 401 and not authed:
            return {
                "fundamento": (
                    f"{method} {path} respondió 401 porque esta fila, sin pulsar Probar con token, "
                    "va SIN Authorization. El JWT del campo no se manda en el candado."
                ),
                "fix": (
                    "Nada que corregir en el candado. Probar con token en POST /periodos espera 400 "
                    "de schema (fecha_fin < fecha_inicio), no 200: un 200 crearía el periodo."
                ),
            }
        if status in {400, 415, 422} and authed:
            if "missing data for required field" in text:
                return {
                    "fundamento": (
                        f"{method} {path} llegó con sesión pero el JSON no trae los campos del formulario."
                    ),
                    "fix": "El body del smoke debe ser el del formulario SPA de esa ruta, con un valor que el schema rechace (no {}).",
                }
            return {
                "fundamento": (
                    f"{method} {path} llegó con sesión y el schema rechazó el body ({status}). "
                    "No se insertó nada en cert."
                ),
                "fix": "Nada que corregir. Un 200 aquí habría creado o mutado el recurso.",
            }
        if contract:
            return {
                "fundamento": f"{method} {path} respondió {status}. Encaja con el contrato ({contract}).",
                "fix": "Nada que corregir.",
            }
        if status == 200:
            return {
                "fundamento": f"{method} {path} respondió 200 con sesión. El flujo opera.",
                "fix": "Nada que corregir.",
            }
        return {
            "fundamento": f"{method} {path} respondió {status}. Encaja con el contrato de esta fila.",
            "fix": "Nada que corregir.",
        }

    if status == 0:
        return {
            "fundamento": "No hubo respuesta HTTP (timeout, DNS o el proceso no escucha).",
            "fix": "Revisa que cpat-api esté Ready y que el smoke alcance http://cpat-api:8000.",
        }

    if "contenidos.cpat.gob.cl" in text or "cpat.devel.dgd.cl" in text or "cpat.prod.dgd.cl" in text:
        return {
            "fundamento": (
                "GET /contenidos/documentos devolvió url_file o document_location de otro ambiente. "
                "El dump dejó s3://contenidos.cpat.gob.cl/... y el listado presignaba ese bucket."
            ),
            "fix": (
                "El API debe presignar con S3_BUCKET_NAME=bucket-cpat-cert (no el host de la columna) "
                "y exponer url_preview=/contenidos/archivo/<id>. Redis documents_* caduca en minutos. "
                "El SPA no hace fetch al bucket (CORS/400)."
            ),
        }

    if "return_cursor" in text:
        return {
            "fundamento": (
                "DbConnector de la librería (db_connector.connector) no acepta return_cursor=True. "
                "caracterizacion/utils/db.py reexporta esa clase; la local que sí lo aceptaba está comentada."
            ),
            "fix": (
                "En el handler de preguntas, no pases return_cursor al conector de librería. "
                "Usa un wrapper o la clase local que expone cursor()."
            ),
        }
    if "create_cron_job" in text or "mostrar_tareas" in text or "no module named 'utils" in text:
        return {
            "fundamento": (
                "Import relativo utils.create_cron_job dentro del handler. "
                "El módulo real es backend.modules.administracion.utils.create_cron_job."
            ),
            "fix": "Cambia el import indentado al paquete del módulo de administración y redespliega cpat-api.",
        }

    if status == 401:
        if kind == "json401":
            return {
                "fundamento": (
                    "POST /refresh del blueprint autenticacion exige un refresh token "
                    "(jwt_required refresh=True). El access de prueba no sirve. "
                    "La prueba «Refresh del JWT de prueba» minta un refresh JWT y pega a POST /refresh."
                ),
                "fix": "Nada que corregir en esta fila. Para renovar, usa la prueba «Refresh del JWT de prueba» (POST /refresh).",
            }
        if authed:
            return {
                "fundamento": (
                    "El API rechazó el Bearer. El JWT no coincide con JWT_SECRET_KEY, "
                    "está vencido (15 min) o no viajó en Authorization."
                ),
                "fix": (
                    "Pega un JWT recién firmado (kubectl mint) o pulsa Probar esta pestaña "
                    "para que el pod firme uno. JWT_SECRET_KEY del smoke debe ser el de Gunicorn."
                ),
            }
        return {
            "fundamento": "Sin Authorization flask-jwt responde 401. En una corrida de candado eso es el contrato.",
            "fix": "Para ejercer la ruta (200), pega el JWT arriba y pulsa Probar en esta fila o Probar esta pestaña.",
        }
    if status == 403:
        return {
            "fundamento": (
                "La sesión llegó y el control de acceso negó. Suele ser institución/perfil "
                "(prueba real: OAE 578, perfil 1), no un JWT inválido."
            ),
            "fix": "Ajusta Institución y Perfil arriba al whoami real y vuelve a Probar. Si el rol no cubre la ruta, usa un perfil que sí.",
        }
    if status == 409:
        return {
            "fundamento": (
                "Conflicto de negocio: el handler no encontró data. "
                "En /contenidos/diagnostico suele ser recomendaciones vacías en cert."
            ),
            "fix": "Carga el catálogo/contenido de cert (recomendaciones del diagnóstico). No es borde ni JWT.",
        }
    if status == 422:
        return {
            "fundamento": "webargs: faltan o no son enteros los headers rut / oae / perfil.",
            "fix": "Completa RUT, institución (578) y perfil (1) arriba y vuelve a Probar.",
        }
    if status in {400, 415}:
        if kind in {"json400", "flask400"}:
            return {
                "fundamento": f"{status} de validación. Encaja con el contrato de esta fila.",
                "fix": "Nada que corregir en el candado. No uses esta ruta para probar negocio.",
            }
        missing = row.get("missing_fields")
        if missing is None:
            missing = missing_required_fields(str(row.get("body") or ""), row.get("request_body"))
        if authed and missing:
            listed = ", ".join(missing)
            return {
                "fundamento": (
                    f"El JWT viajó. El schema pide campos que no iban en el JSON: {listed}."
                ),
                "fix": (
                    "Completa esos campos en el recuadro JSON de esta fila (el panel los deja vacíos) "
                    "y pulsa Probar. El body de catálogo debe cubrir el formulario SPA y fallar por "
                    "regla de negocio, no por campos ausentes."
                ),
            }
        if authed:
            return {
                "fundamento": (
                    f"{status} con sesión: el schema o las fechas rechazaron el body. "
                    "No se escribió en cert."
                ),
                "fix": "Nada que corregir si el cuerpo nombra fecha_fin / solape. Un 200 crearía el periodo.",
            }
        return {
            "fundamento": f"{status} de validación o Content-Type. El body o los headers no son los que el handler espera.",
            "fix": "Abre el cuerpo de la respuesta. Completa query/JSON según el curl; no es un fallo de JWT si ya viajó.",
        }
    if status == 404:
        if kind == "cert_off":
            return {
                "fundamento": "Login local apagado. Encaja con cert.",
                "fix": "Nada que corregir.",
            }
        if "ayuda" in path:
            return {
                "fundamento": "La ruta respondió; el documento de ayuda no está cargado en cert.",
                "fix": "Carga el contenido de ayuda (id de la ruta) o ignora este aviso: no es borde.",
            }
        return {
            "fundamento": f"No hay recurso en {path} (handler 404 o path mal publicado en el Ingress).",
            "fix": "Confirma el path en values-cpat-api-cert y que el dato exista en RDS/S3 de cert.",
        }
    if status == 405:
        return {
            "fundamento": "El Ingress o el Flask no aceptan este método en este path (a menudo gana el SPA).",
            "fix": "Prueba in-cluster contra http://cpat-api:8000. En el host público solo paths de API order 20.",
        }
    if status in {301, 302, 303, 307, 308}:
        if kind == "redirect":
            return {
                "fundamento": f"{status} hacia ClaveÚnica. Encaja con el arranque OAuth.",
                "fix": "Nada que corregir.",
            }
        return {
            "fundamento": f"{status} inesperado. FORCE_HTTPS o un proxy está redirigiendo la sonda.",
            "fix": "En el pod API FORCE_HTTPS=false. Las sondas internas deben ser HTTP.",
        }
    if status >= 500:
        if pid == "ses-instituciones" or path.rstrip("/") == "/instituciones":
            return {
                "fundamento": (
                    f"GET /instituciones reventó ({status} HTML). El handler institutions() "
                    "delegó en InstitutionsEndpoints y no devolvió JSON."
                ),
                "fix": "Mira el traceback de gunicorn en cpat-api al pegar GET /instituciones con el JWT de prueba.",
            }
        return {
            "fundamento": (
                f"{status} del handler: excepción no capturada (import, DB, S3). "
                "No es el candado de JWT."
            ),
            "fix": "Abre el cuerpo de esta fila y los logs de cpat-api. Corrige el código o el dato de cert y redespliega.",
        }
    if contract and ok and warn:
        return {
            "fundamento": row.get("verdict") or f"{status} con aviso.",
            "fix": "Revisa el cuerpo. El candado o el contenido no es el 200 de negocio.",
        }
    return {
        "fundamento": row.get("verdict") or f"{method} {path} → {status}.",
        "fix": "Abre cuerpo y headers. En rutas de negocio el objetivo de Probar es 200.",
    }


def advice_for_infra(row: dict) -> dict:
    ok = bool(row.get("ok"))
    pid = row.get("id") or ""
    detail = str(row.get("detail") or row.get("verdict") or "")
    if ok:
        return {
            "fundamento": f"{row.get('name')}: {detail or 'ok'}.",
            "fix": "Nada que corregir.",
        }
    if pid == "infra-redis" or "PING" in detail:
        return {
            "fundamento": "Redis no respondió PONG. API y workers RQ no tienen cola ni cache.",
            "fix": "Revisa el Service redis:6379 en ns cpat-cert y REDIS_HOST/PORT del pod.",
        }
    if pid == "infra-workers":
        return {
            "fundamento": f"Hay menos de 4 workers RQ registrados. {detail}",
            "fix": "Revisa los 4 deployments worker (administracion, auditoria, rnt_integracion, reportes).",
        }
    if pid == "infra-sts" or "IRSA" in detail or "NoCredentials" in detail:
        return {
            "fundamento": "El pod no asumió el rol cpat-cert-api-s3 (IRSA).",
            "fix": "ServiceAccount cpat-api debe anotar el rol. Sin eso boto3 no habla con S3.",
        }
    if pid == "infra-s3-prefix":
        return {
            "fundamento": f"Faltan prefijos en el bucket. {detail}",
            "fix": "Crea cargas/ documentos/ errores/ plantillas/ reports/ transacciones/ versiones/ en bucket-cpat-cert.",
        }
    if pid == "infra-s3-canary":
        return {
            "fundamento": f"Put/Get/Delete del canario falló. {detail}",
            "fix": "Permisos s3:PutObject/GetObject/DeleteObject del rol IRSA sobre bucket-cpat-cert/_smoke/.",
        }
    return {
        "fundamento": detail or "Fallo de infra.",
        "fix": "Revisa Redis, workers RQ o IRSA/S3 según el id de la fila.",
    }
