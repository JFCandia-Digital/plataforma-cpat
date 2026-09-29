# Changelog · rama `cert`

Empaque y arranque local. Mapa del producto: [docs/mapa-del-sistema.md](docs/mapa-del-sistema.md).

## 2026-09-29

### Dónde vive cada despliegue

Los values del API, los workers, Redis y el smoke están en `backend/helm/`. La imagen del API se arma con `docker/backend/Dockerfile` y la del front con `docker/frontend/Dockerfile`. El chart compartido sigue leyendo `app_code/helm/values.yaml`: el workflow copia ahí el values ya reemplazado, justo antes de instalar.

### Migraciones

Las migraciones Alembic viven en `database/` de este repo. El notebook (`dev_up` contra el Postgres del `.env`) y el workflow `cpat-api-cert` corren `alembic upgrade head` ahí antes de servir. El workflow no clona otro repositorio para el esquema. `--no-migrate` lo salta. El proceso del API no migra solo. El driver es `psycopg2-binary`: `aws-psycopg2` no carga en Python 3.13. `python3 scripts/db_migration_check.py` crea, aplica y deshace una revisión en una Postgres de Docker, sin usar la base del `.env`. En cert, Alembic corre en la imagen `python:3.13` porque el runner no tiene `python3-venv`. Si la versión guardada es del módulo `migracion`, se marca el head de producto ya aplicado y no se recrea el esquema.

## 2026-09-29

### Libs dentro de backend

Los conectores viven en `backend/libs/`. El proceso sigue importándolos por su nombre (`db_connector`, `jwt_connector`, …). El workflow del API dispara con `backend/**`, así que un cambio ahí redespliega. Al armar el `.env`, el script deja en `.not.env.for.delete` los nombres que el backend no lee, para borrarlos a mano. El front se instala con el `yarn.lock` del repo. `npm install` también, porque `.npmrc` trae `legacy-peer-deps`.

## 2026-09-24

### Monorepo y trazas

`frontend/` vive al lado de `backend/`. Un push a `frontend/` corre `cpat-front-cert` (Environment `cert-front`, las mismas variables que el repo `cpat-front`). Un push a `backend/` sigue corriendo solo el API. El repo `cpat-front` sigue desplegando en paralelo.

El API y los workers envían trazas a Alloy (`http://alloy.grafana.svc.cluster.local:4318`) con `opentelemetry-instrument`. En el notebook `OTEL_SDK_DISABLED=true`. El front manda las trazas del navegador a `/otlp` y nginx las reenvía a Alloy.

## 2026-09-21

### Notebook en Windows, Linux y macOS

El arranque nombra los tres sistemas: `python3` en Linux y macOS (Intel o Apple Silicon; si `python3` es el del sistema, `python3.13`) y `py -3` en Windows. El script elige waitress o gunicorn, busca Python 3.13, y avisa si falta pango o libpq.

### Credenciales del notebook

La base se configura con `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASS` y `DB_DATABASE`. S3, con `AWS_ACCESS_KEY_ID` y `AWS_SECRET_ACCESS_KEY` en el mismo `.env`. No hace falta un perfil ni la CLI de AWS.

### Una guía y un comando

La entrada al notebook es [docs/guia-del-desarrollador.md](docs/guia-del-desarrollador.md) y `python3 scripts/dev_up.py --stack host-env-db`. Ahí quedó el arranque, las otras formas del comando y dónde está cada módulo.

### Primer día en el notebook

El camino de todos los días es API en tu máquina, Redis en Docker y Postgres de cert: `./scripts/dev-up.sh --stack host-env-db`. La base de Docker solo crea el schema `cpat`, vacío. Si ClaveÚnica no tiene localhost, `POST /auth/local` y abrir `/auth/callback?token=&rut=` en el front. El esquema de tablas está en `database/` de este repo. El proceso del API no corre migraciones al partir; lo hace el notebook antes de servir.

### Cuándo corre el workflow de cert

`cpat-api-cert` no corre en todo push a `cert`. Dispara si cambia `backend/` (incluye `backend/helm/`), `database/`, `docker/backend/` o `pyproject.toml`. Docs, scripts y `docker-compose.yml` no redespliegan. Se puede lanzar a mano (Run workflow).

### Diagramas del mapa

Mismos casos, secuencias y estados en `docs/mapa-del-sistema.md` y `docs/cert-refactor.md`: un paso por dibujo, de arriba hacia abajo, sin flechas cruzadas. Las secuencias van numeradas.

## 2026-09-19

### Libs que el API no usa

`backend/` no las importaba. Se eliminan:

- `libs/smorest-crud` (y la path-dep en `pyproject.toml`)
- `libs/flask-acl`
- `libs/base-models`
- `libs/roles_and_permissions`
- `libs/sqlalchemy-softdelete`

Siguen: `auditoria-service`, `check_permission`, `claveunica`,
`constantes`, `db-connector`, `jwt-connector`, `log-connector`, `logger`.

**Delta de empaque (no es lib de negocio):** `gunicorn`, `waitress`, `flask-talisman`
siguen en `pyproject.toml` porque cert es un solo proceso + Swagger con CSP.

Validar: `python3 -m unittest tests.test_libs_alignment`.

### Residual de logging por MS + `db-connector`

- Se elimina `backend/modules/transaccion/config/log_config.yaml` (nadie lo leía). El log lo abre `log-connector`.
- `libs/db-connector` mantiene pool y `Cache` en el conector (un solo gunicorn).

Validar: `python3 -m unittest tests.test_libs_alignment`.

### Nueva estructura (sin simular los MS)

La guía del desarrollador: el código de cada módulo está en
`backend/modules/`. Un host, puerto **8000**. No se publican 8001–8007 ni
alias `cpat-administracion`: hay que apuntar el front a este API.

### Arranque local a elección

`scripts/dev_up.py` (sin flags) abre un menú: todo Docker, API en el host,
tu Postgres, o solo el `.env`. `--stack` y `--workers` si no quieres el menú.
Postgres Docker en **5433**. La base Docker sale vacía.

### Mapa del sistema

[docs/mapa-del-sistema.md](docs/mapa-del-sistema.md): actores, casos de uso, secuencias
(login, JWT+pool, periodos, transacciones, documentos, reportes, Swagger, formulario PA,
carga masiva, RNT, auditoría) y flujos (Ingress, sesión SPA, estados de job/periodo).
No cambia comportamiento.
