# Devel es la ley

Este repo en `cert` es **el mismo negocio que ustedes ya conocen** en `devel`: autenticación, administración, caracterización, contenidos, transacciones, reportes, auditoría.

La diferencia no es “otro producto”. Es **empaquetado**: un solo proceso Flask, un solo host (`cpat.cert.digital.gob.cl`), sin Envoy. El código de las rutas se lee igual.

Si algo no está en esta página, es que **sigue a devel**. Si hay un delta, está acá con extracto y el porqué.

Arranque en el laptop (Windows / Linux / Mac Intel / Mac M): [`scripts/dev_up.py`](../scripts/dev_up.py). Pegá el `.env` en `scripts/env.local`.

Diagramas (contexto, casos de uso, secuencias, flujos): [`mapa-del-sistema.md`](mapa-del-sistema.md).

---

## Lo que vas a reconocer

### Login — módulo `autenticacion`

En devel vive en `projects/autenticacion`. En cert es el mismo archivo, mismo contrato, mismo `CLAVE_UNICA_*`:

```
GET /oauth
GET /callback/claveunica
POST /refresh
```

**devel** (`projects/autenticacion/autenticacion/routes/autenticacion.py`):

```python
@blp.route("/oauth")
class UserOAuth(MethodView):
    def get(self):
        ...
        url = oauth2_claveunica.get_url_login_claveunica(
            os.getenv('CLAVE_UNICA_AUTH_ENDPOINT'),
            os.getenv('CLAVE_UNICA_CLIENT_ID'),
            os.getenv('CLAVE_UNICA_REDIRECT_URI'), state)
        return redirect(url)
```

```python
return redirect(f"{os.getenv('BASE_URL')}auth/callback?token={access_token}&rut={rut}")
```

**cert** (`backend/modules/autenticacion/routes/autenticacion.py`): las mismas líneas. Solo cambia el import de paquete (`backend.modules.autenticacion…` en lugar de `config` / `repositorio` sueltos), porque ahora hay un solo Python package.

El SPA entra a `{API_OAUTH}/oauth` y aterriza en `/auth/callback?token=&rut=`. No hay un segundo módulo de login.

### Swagger

**devel** (app de autenticacion):

```python
app.config["OPENAPI_URL_PREFIX"] = "/"
app.config["OPENAPI_SWAGGER_UI_PATH"] = "/docs"
```

**cert** (`backend/swagger_policy.py` → `backend/app.py`): las mismas dos claves. UI en `GET /docs`, spec en `GET /openapi.json`.

Talisman es **delta de cert** (el MS de devel no lo trae). Flask-smorest pinta la UI con JS/CSS de `cdn.jsdelivr.net`, un script inline y, en DevTools, pide `swagger-ui.css.map`. Si la CSP queda en `default-src 'self'` (o `connect-src 'self'`), o la página se ve en blanco o queda un rojo en Consola. No se apaga Talisman: `talisman_csp()` admite ese CDN en `script-src` / `style-src` / `connect-src` y `'unsafe-inline'` para arrancar SwaggerUI.

El bookmark viejo `/docs-spec/docs` **redirige** a `/docs` (`install_swagger_aliases`). No hay una segunda UI.

#### Cómo comprobarlo (en este orden)

1. **Sin cluster** (cualquier laptop):  
   `python3 -m unittest tests.test_swagger_ui tests.test_auth_module.AuthModuleAlignmentTest.test_factory_uses_devel_swagger_and_autenticacion_prefix`
2. **Laptop con el API arriba**: `python3 scripts/dev_up.py` → http://127.0.0.1:8000/docs  
   Tiene que verse Swagger UI, no un JSON 404 ni una hoja en blanco. F12 → Consola: cero errores de Content-Security-Policy.
3. **Cert, tras deploy de esta rama**: https://cpat.cert.digital.gob.cl/docs  
   El alias https://cpat.cert.digital.gob.cl/docs-spec/docs debe 302 a `/docs`.
4. **Smoke** (panel `/_smoke`, pestaña Salud): filas `salud-docs` y `salud-docs-alias`.

| Qué ves | Qué es | Qué no hacer |
|---|---|---|
| `{"code":404}` en `/docs` | Imagen anterior: la UI vivía en `/docs-spec/docs` | No inventar otro prefijo OpenAPI |
| HTML en blanco o consola `cdn.jsdelivr.net` / `default-src 'self'` / `connect-src 'self'` (el `.css.map`) | Talisman sin la política de `swagger_policy.py` | No poner `content_security_policy=False` |
| HTML de Nuxt en `/docs` | El Ingress no manda `/docs` al API | No “arreglarlo” en el front |

### Logs y auditoría

`libs/log-connector` (hora `America/Santiago`) y `auditoria_service` + `@audit.web_audit` como en devel reciente. No hay que reaprender el formato de log.

---

## Deltas de cert (los únicos que hay que tener en la cabeza)

Cada fila: qué verás → extracto devel → extracto cert → por qué existe → cómo trabajarlo.

### 1. Un proceso, no seis

| | |
|---|---|
| **Qué** | En devel cada MS es un Flask. En cert todos los blueprints se registran en `backend/app.py`. |
| **Por qué** | Cert no usa Envoy ni un NLB por servicio. Un Ingress, un host, un Gunicorn. |
| **Cómo** | Las URLs de negocio no cambian (`/usuarios`, `/periodos`, `/transacciones`, …). Las variables `CARACTERIZACION_URL`, `PERIODOS_SRV_URL`, etc. apuntan a `http://cpat-api:8000` (el proceso se llama a sí mismo). |

### 2. Carpeta `backend/` (antes se llamó `cpat_api/`)

| | |
|---|---|
| **Qué** | El paquete Python se llama `backend`. Helm/ECR/health siguen siendo `cpat-api`. |
| **Por qué** | Nombre que el equipo pide para tomar el repo. No cambia el contrato HTTP. |
| **Cómo** | `gunicorn … backend.wsgi:application` · `python -m backend.worker` · `from backend.modules.autenticacion…` |

### 3. `PREFIX` vacío

**devel**:

```python
api.register_blueprint(autenticacion_blueprint, url_prefix=os.getenv("PREFIX"))
```

**cert**:

```python
api.register_blueprint(autenticacion_blp, url_prefix=os.getenv("PREFIX") or None)
```

En el monolito `PREFIX=` vacío: `/oauth` queda en la raíz, igual que si el MS de devel corre sin prefijo. Si en devel usabas un PREFIX, acá no hace falta: no hay otro servicio compitiendo por el path.

### 4. JWT de 4 horas (no los 5 minutos del MS)

**devel** (app de autenticacion):

```python
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(minutes=5)
app.config["JWT_REFRESH_TOKEN_EXPIRES"] = timedelta(hours=4)
```

y el redirect **no entrega** el refresh al SPA (aunque el log sí lo menciona):

```python
logging.info(f"URL: {os.getenv('BASE_URL')}auth/callback?token={access_token}&refresh_token={refresh_token}&rut={rut}")
return redirect(f"{os.getenv('BASE_URL')}auth/callback?token={access_token}&rut={rut}")
```

**cert** (`backend/app.py`):

```python
# El redirect de autenticacion (devel) no pasa refresh_token al SPA.
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=4)
app.config["JWT_REFRESH_TOKEN_EXPIRES"] = timedelta(hours=4)
```

No tocamos su `routes/autenticacion.py`. `POST /refresh` sigue ahí, con `jwt_required(refresh=True)`, para quien sí mande un refresh JWT. El SPA de cert, igual que el redirect de devel, solo recibe `token` y `rut`.

### 5. `BASE_URL` con slash final

Su redirect concatena `BASE_URL` + `auth/callback`. Si el valor es `https://cpat.cert.digital.gob.cl` **sin** `/`, queda `…clauth/callback`.

Helm cert: `BASE_URL: https://cpat.cert.digital.gob.cl/`  
Local: `BASE_URL=http://localhost:3000/`

Eso no es un cambio de lógica: es el valor que el código de devel ya espera.

### 6. `POST /auth/local` — solo laptop

No está en devel. Archivo `backend/auth_local.py`. En el cluster (`ENVIRONMENT=cert`) responde **404**.

Sirve cuando ClaveÚnica no tiene registrado `http://127.0.0.1:8000/callback/claveunica`. No reemplaza `/oauth`.

### 7. Un bucket S3

En devel cada MS tenía bucket propio (`contenidos.cpat.devel…`, `transacciones.cpat.devel…`, …). En cert: `bucket-cpat-cert` + prefijos (`documentos/`, `transacciones/cargas/`, `reports/`, …). Las variables `S3_BUCKET_NAME`, `S3_UPLOAD_BUCKET`, `S3_REPORTS_BUCKET` apuntan al mismo nombre. El código de cada módulo sigue leyendo **su** variable.

### 8. Datos del laptop = RDS y S3 de **cert**

El código es devel. Los datos del laptop no son Aurora devel ni los buckets devel.

VPN (`10.77.40.0/24`) + SSO `ctw_cpat_cert`. Redis sí es local (Docker, puerto host **6380**).

### 9. Libs = las de devel

**devel** (`cpat-ms-backend-api-devel/libs`): `auditoria-service`, `check_permission`, `claveunica`, `constantes`, `db-connector`, `jwt-connector`, `log-connector`, `logger`.

**cert** queda con las mismas. Se sacaron las que devel ya no tiene y que `backend/` no importaba:

`smorest-crud`, `flask-acl`, `base-models`, `roles_and_permissions`, `sqlalchemy-softdelete`.

Comprobar: `python3 -m unittest tests.test_libs_alignment`.

Lo que **sí** queda de más en `pyproject.toml` es empaque de un solo proceso (no son libs de negocio): `gunicorn`, `waitress`, `flask-talisman`. Ver § Swagger y el Compose.

### 10. `db-connector`: pool, no un TCP por request

**devel** (`libs/db-connector/db_connector/connector.py`): cada `with DbConnector()` abre `psycopg2.connect`. `Cache` vive en `caracterizacion/utils/db.py`.

**cert**: el mismo conector, más `ThreadedConnectionPool` (`DB_POOL_MIN` / `DB_POOL_MAX`) y `Cache` en el mismo archivo. Motivo: un solo proceso gunicorn + varios módulos; sin pool se acaba el RDS. `DB_PORT` (nunca el `PORT` de gunicorn). Tras fork: `reset_pools()`.

El yaml `backend/modules/transaccion/config/log_config.yaml` era leftover del MS: el formato lo fija `log-connector` al importar `backend/app.py`. No se reintroduce.

---

## Variables: las de devel, con nombres del módulo autenticacion

Usá los nombres que ya tiene `autenticacion` en devel:

`CLAVE_UNICA_CLIENT_ID`, `CLAVE_UNICA_CLIENT_SECRET`, `CLAVE_UNICA_REDIRECT_URI`, `CLAVE_UNICA_AUTH_ENDPOINT`, `CLAVE_UNICA_OPENID_TOKEN`, `CLAVE_UNICA_OPENID_USER_INFO`, `JWT_SECRET_KEY`, `BASE_URL`, `PREFIX`, `REDIS_URL`.

Aliases viejos del primer empaquetado (`CU_*`, `REDIRECT_URL`, `LOG_CONFIG`, `DOMAIN_API`) **no hacen falta**. Lista en `.env.example` sección B. `scripts/dev_up.py` reconoce algunos y los pasa al nombre de devel.

`CLAVE_UNICA_REDIRECT_URI` es la del **API** (`…/callback/claveunica`), no la del Nuxt. ClaveÚnica ya usaba ese path; en cert lo atiende Flask (Ingress order 20).

---

## Cómo tomarlo mañana

1. Pegá el `.env` (formato `KEY=value`) en `scripts/env.local`.
2. `python3 scripts/dev_up.py` (Windows: `py -3 scripts\dev_up.py` o `scripts\dev-up.cmd`).
3. Swagger: http://127.0.0.1:8000/docs  (si queda en blanco, docs/devel-es-la-ley.md § Swagger)
4. Front: `API_OAUTH=http://127.0.0.1:8000` → el login es **su** `/oauth`.

Si algo del negocio se siente distinto a devel, primero mirá esta página. Si no está acá, es un bug o un pedido nuevo: no “otra arquitectura”.
