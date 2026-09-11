"""Flujos del monolito cert interpretados desde las rutas Flask y el SPA.

Cada Probe es un chequeo que el panel puede repetir con curl.
No se marca un 500 como éxito: si el errorhandler del módulo convierte
un 401 de JWT en 500, queda como aviso (la ruta existe, el status miente).
"""

from __future__ import annotations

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
    json_body: dict | None = None
    extra_headers: dict = field(default_factory=dict)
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
        "/docs-spec/docs",
        "swagger",
        "flask-smorest: OPENAPI_URL_PREFIX=/docs-spec y SWAGGER_UI_PATH=/docs. GET /docs a secas es 404.",
        "200 con swagger-ui en /docs-spec/docs. El Ingress publica /docs-spec (Prefix).",
    ),
    _p(
        "auth-login-vacio",
        "Auth y ClaveÚnica",
        "Login sin code/state",
        "POST",
        "/auth/login",
        "json400",
        "El SPA, tras /callback/claveunica, hace POST /auth/login con {code, state}.",
        "400 {\"detail\":\"code y state requeridos\"}. Un 415 es falta de JSON. Un 200 sería un login abierto.",
        json_body={},
    ),
    _p(
        "auth-refresh-vacio",
        "Auth y ClaveÚnica",
        "Refresh sin token",
        "POST",
        "/auth/refresh",
        "json400",
        "El SPA reemite JWT con el access vencido (allow_expired).",
        "400 {\"detail\":\"token requerido\"}.",
        json_body={},
    ),
    _p(
        "auth-refresh-basura",
        "Auth y ClaveÚnica",
        "Refresh con token inválido",
        "POST",
        "/auth/refresh",
        "json403",
        "decode_token(allow_expired=True) debe rechazar basura.",
        "403 {\"detail\":\"El token venció o no es válido\"}.",
        json_body={"token": "no-es-un-jwt"},
    ),
    _p(
        "auth-verify-sin-headers",
        "Auth y ClaveÚnica",
        "Verify sin Authorization ni rut",
        "POST",
        "/auth/verify",
        "json403",
        "Compatibilidad: el monolito valida headers rut/oae/perfil contra ClaveÚnica y la DB.",
        "403 {\"detail\":\"Unauthorized: falta header authorization\"}.",
        json_body={},
    ),
    _p(
        "auth-local-apagado",
        "Auth y ClaveÚnica",
        "Login local deshabilitado en cert",
        "POST",
        "/auth/local",
        "cert_off",
        "Solo ENVIRONMENT=local|dev|devel. En cert no puede emitir JWT de un RUT.",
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
        "Ruta legado del módulo autenticacion: redirige al authorize de ClaveÚnica. El SPA moderno no depende de ella.",
        "302/301 hacia accounts.claveunica.gob.cl. Si es 500, faltan CLAVE_UNICA_* en el pod.",
        scopes=("incluster",),
    ),
    _p(
        "auth-callback-api",
        "Auth y ClaveÚnica",
        "Callback Flask (solo in-cluster)",
        "GET",
        "/callback/claveunica",
        "flask400",
        "El paquete autenticacion todavía tiene GET /callback/claveunica. En el ALB gana el SPA (order 100). Contra cpat-api:8000 se ve Flask.",
        "400 Expired State (sin code/state en cache). No debe ser HTML del Nuxt aquí.",
        target="api",
        scopes=("incluster",),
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
        "Vuelta de ClaveÚnica",
        "GET",
        "/callback/claveunica",
        "spa",
        "ClaveÚnica redirige aquí. La página Vue canjea el code con POST /auth/login.",
        "200 HTML del SPA. Si responde Flask 400, el Ingress del API publicó /callback.",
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
        "Alta desde management/userandprofile/newuser.",
        "Sin JWT: 401. No debe crear nada.",
        json_body={"rut": "1"},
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
        "newperiod: POST /periodos con el cuerpo del formulario.",
        "401 sin JWT. No debe abrir un periodo.",
        json_body={},
    ),
    _p(
        "adm-estado-periodo",
        "Administración",
        "Estado del periodo",
        "GET",
        "/estado-periodo",
        "jwt",
        "Home: PeriodState consulta si la institución está dentro del periodo.",
        "401 sin token.",
    ),
    _p(
        "adm-estado-cumplimiento",
        "Administración",
        "Estado de cumplimiento",
        "GET",
        "/estado-cumplimiento",
        "jwt",
        "Home / estadísticas de avance por OAE.",
        "401 sin token.",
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
        "Sube el xlsx y encola trabajo RQ administracion_process.",
        "401 sin JWT.",
        json_body={},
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
        "422 UnprocessableEntity si faltan headers. No 405.",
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
        "pages/resources y management/contents. No existe GET /contenidos (eso daba 404 y no medía nada).",
        "401/403 de check_permission o JWT. 404 aquí es ruta mal publicada.",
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
        "Alta de documento sin JWT",
        "POST",
        "/contenidos/documentos",
        "gap_write",
        "crear_registro_documento no tiene jwt_required. El refactor no añadió el candado.",
        "401/403 = cerrado. 422/400/200 = se procesó sin sesión (aviso o fallo).",
        json_body={},
    ),
    _p(
        "cnt-faq-post",
        "Contenidos y ayuda",
        "Alta de FAQ sin JWT",
        "POST",
        "/ayuda/preguntas_frecuentes",
        "gap_write",
        "Hay handlers de FAQ sin check_permission. POST no debería crear nada anónimo.",
        "401/403 cerrado. Otro 2xx/4xx de validación = gap.",
        json_body={},
    ),
    _p(
        "auth-refresh-legacy",
        "Auth y ClaveÚnica",
        "POST /refresh (blueprint autenticacion)",
        "POST",
        "/refresh",
        "jwt",
        "Ruta legado jwt_required(refresh=True). El SPA cert usa /auth/refresh, no esta.",
        "401 sin refresh token. No está en el Ingress: en el ALB gana el SPA (405).",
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
    ),
    _p(
        "ses-estado-periodo",
        "Sesión · home del SPA",
        "Estado del periodo (home)",
        "GET",
        "/estado-periodo",
        "session200",
        "pages/home llama getPeriodsStatusService → GET /estado-periodo?oae_id=&modulo=caracterizacion.",
        "200 JSON. Si falla, el home no pinta PeriodState.",
        query="?oae_id={oae}&modulo=caracterizacion",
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
        "/caracterizacion",
        "session200",
        "pages/records → GET /caracterizacion con los tres headers.",
        "200 JSON. Es el tablero de PA/TR/PT.",
        scopes=("incluster",),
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
    ),
    _p(
        "ses-documentos",
        "Sesión · recursos del SPA",
        "Documentos / recursos",
        "GET",
        "/contenidos/documentos",
        "session200",
        "pages/resources y management/contents.",
        "200 JSON.",
        scopes=("incluster",),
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
    ),
    _p(
        "ses-refresh",
        "Sesión · el negocio opera",
        "Refresh del JWT de prueba",
        "POST",
        "/auth/refresh",
        "session200",
        "El SPA reemite el access. Body {token: <jwt>}.",
        "200 {token: ...}.",
        json_body={"token": "{jwt}"},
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
        "ses-carga-masiva",
        "Sesión · el negocio opera",
        "Carga masiva",
        "GET",
        "/carga-masiva",
        "session200",
        "Pantalla de plantillas y estado de cargas.",
        "200 JSON.",
        scopes=("incluster",),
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
    ),
    _p(
        "ses-preguntas",
        "Sesión · registros del SPA",
        "Preguntas del formulario PA",
        "GET",
        "/caracterizacion/formulario/pregunta",
        "session200",
        "pages/records/form carga el cuestionario.",
        "200 JSON de preguntas.",
        scopes=("incluster",),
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
        "do": "El pod firma un JWT Flask (mismo secret que Gunicorn) para el RUT 44444444, perfil admin. Es el mismo tipo de token que deja POST /auth/login después de ClaveÚnica, sin pasar por OAuth. El valor del token no se muestra: esta página es pública.",
        "ok": "200 JSON con rut y roles. Ahí sale la institución (oae) que usan los pasos siguientes.",
    },
    {
        "id": "ses-estado-periodo",
        "n": 4,
        "title": "Home: estado del periodo",
        "do": "La misma llamada que pages/home. Lleva Bearer + rut/oae/perfil y ?oae_id=&modulo=caracterizacion.",
        "ok": "200 JSON. Si 401, la sesión del paso 3 no vale. Si 400, faltó la query.",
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
        "do": "POST /auth/refresh con el token de prueba. El SPA hace esto cuando el access vence.",
        "ok": "200 {token: …}. El nuevo valor tampoco se imprime.",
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
            "Ruta Flask legado. En el ALB gana el SPA.",
            False,
            "En público no debe ejecutarse. In-cluster prueba que Flask sigue ahí.",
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


def evaluate(probe: Probe, status: int, ctype: str, body: bytes, authed: bool = False) -> dict:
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
        ok = status == 200 and is_swagger(body) and not spa
        return {**base, "ok": ok, "warn": False, "verdict": "Swagger" if ok else "no es swagger-ui"}
    if kind == "json400":
        ok = status in {400, 415}
        return {**base, "ok": ok, "warn": False, "verdict": "validación de body" if ok else f"status {status}"}
    if kind == "json403":
        ok = status == 403
        return {**base, "ok": ok, "warn": False, "verdict": "rechazo esperado" if ok else f"status {status}"}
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
                "ok": True,
                "warn": True,
                "verdict": "403 con sesión: el perfil de prueba no tiene esa política. No es un agujero; el control de acceso actúa.",
            }
        return {
            **base,
            "ok": False,
            "warn": False,
            "verdict": f"con JWT de prueba status={status} (se esperaba 200 de negocio)",
        }
    if authed and kind in {"jwt", "headers", "perm", "gap_write", "public_legacy", "flask400"}:
        if spa:
            return {**base, "ok": False, "warn": False, "verdict": "SPA en ruta de API"}
        if status == 200:
            return {**base, "ok": True, "warn": False, "verdict": "200 con el token pegado · el flujo opera"}
        if status == 401:
            return {**base, "ok": False, "warn": False, "verdict": "401 con el token pegado: no fue aceptado"}
        if status == 403:
            return {
                **base,
                "ok": True,
                "warn": True,
                "verdict": "403 con el token: política/perfil, no falta de JWT",
            }
        if status in {400, 404, 405, 409, 415, 422}:
            return {
                **base,
                "ok": True,
                "warn": True,
                "verdict": f"{status} con token: validación o recurso; la sesión sí llegó",
            }
        return {**base, "ok": False, "warn": False, "verdict": f"{status} con el token pegado"}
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
        401: "falta JWT (flask-jwt)",
        403: "permiso / verify",
        422: "faltan headers rut / oae / perfil (webargs)",
    }.get(status, kind)
