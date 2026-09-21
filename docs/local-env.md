# Entorno local del API CPAT

El camino de todos los días está en **[guia-del-desarrollador.md](guia-del-desarrollador.md)** (sección 2): API en tu máquina, Redis en Docker, Postgres de cert. Esta página es el detalle de la red, las variables y las otras pilas.

En el notebook vas a necesitar tres piezas:

- **Redis** en Docker (caché y colas). Desde tu máquina se ve en el puerto `6380`.
- **Postgres de cert**, el del `.env` (`--stack host-env-db`). Es el que tiene usuarios y perfiles.
- **S3**, solo si vas a subir archivos: el bucket que indiques en el `.env`.

Si venías de varios microservicios: **[bienvenida.md](bienvenida.md)**. Atlas del producto: **[mapa-del-sistema.md](mapa-del-sistema.md)**.

No hay un script que arme el `.env` desde AWS. Pega el archivo que te pasaron en `scripts/env.local` (está fuera de git). Por favor no copies dumps de cert ni de producción al notebook, ni subas secretos al repositorio.

La base de Docker (`--postgres local`, puerto `5433`) solo crea el schema `cpat`. Está vacía: `POST /auth/local` no va a encontrar un RUT. Sirve si quieres un Postgres propio, no para ver el producto.

---

## 0. Un comando

El de todos los días:

```bash
aws sso login --profile ctw_cpat_cert
./scripts/dev-up.sh --stack host-env-db
scripts\dev-up.cmd --stack host-env-db
```

Sin flags abre el menú. Atajos:

| Qué quieres | Comando | Qué vas a ver |
|---|---|---|
| API en tu máquina + Postgres del `.env` | `--stack host-env-db` | Usuarios y perfiles de cert. Es el camino de la guía. |
| API en tu máquina + base Docker | `--stack host-local-db` | Schema `cpat` vacío. El login no encuentra RUT. |
| Todo en Docker, base del `.env` | `--stack docker-env-db` | El contenedor no usa la VPN de tu máquina. |
| Todo en Docker, base Docker | `--stack docker` | Redis + API + schema vacío. |
| También workers de cola | agrega `--workers` | Mismas colas, misma imagen. |

Tabla por sistema operativo (Python 3.13, Poetry, Docker, WeasyPrint, waitress en Windows): **[scripts/README.md](../scripts/README.md)**.

`--check` prueba Redis y la base y no arranca el API. `--init` crea un `env.local` vacío. El script no acepta un `kubectl describe` pegado como si fuera un `.env`.

---

## 1. Una vez en la máquina

1. VPN a la red compartida (`10.77.40.0/24`). Sin VPN la base remota no responde. El grupo de seguridad de esa base **no** se abre a internet.
2. Inicio de sesión AWS (SSO):

```bash
aws sso login --profile ctw_cpat_cert
eval "$(aws configure export-credentials --profile ctw_cpat_cert --format env)"
export AWS_REGION=us-west-2
export AWS_PAGER=""
```

3. Python **3.13** y Poetry en este repo; Node y Yarn en `cpat-front`.
4. Docker Desktop (o engine + compose) para Redis.

---

## 2. Completar el `.env` (si no te pasaron uno)

| Variable | De dónde sale | Nota |
|---|---|---|
| `DB_PASS` | Secrets Manager `rds-cpat-cert/user=app_cpat_cert` (campo password) | Usuario `app_cpat_cert` |
| `JWT_SECRET_KEY` | Environment `cert` de GitHub, o el ConfigMap `cpat-api` en el namespace `cpat-cert` | Tiene que ser **la misma** clave que el cluster si vas a mezclar tokens |
| `CLAVE_UNICA_CLIENT_ID` / `_SECRET` | Environment `cert` de GitHub | El mismo client que el cluster |
| `AWS_PROFILE` | `ctw_cpat_cert` | boto3 usa SSO. **No** pongas `AWS_ACCESS_KEY_ID` en el archivo |

Estos comandos imprimen secretos: no los pegues en el chat ni en git.

```bash
aws secretsmanager get-secret-value \
  --secret-id 'rds-cpat-cert/user=app_cpat_cert' \
  --profile ctw_cpat_cert --region us-west-2 \
  --query SecretString --output text
```

Clave JWT del cluster (si tienes kubeconfig del runner o SSO):

```bash
kubectl -n cpat-cert get cm cpat-api -o jsonpath='{.data.JWT_SECRET_KEY}'
```

El script de arranque traduce nombres viejos (`CU_*` → `CLAVE_UNICA_*`, `DB_PASSWORD` → `DB_PASS`), deja Redis en `127.0.0.1:6380`, pone `ENVIRONMENT=local`, `FORCE_HTTPS=false` y el slash final de `BASE_URL`.

### ClaveÚnica en el notebook

El módulo `autenticacion` hace este recorrido:

1. El front llama `GET {API}/oauth`.
2. El API redirige a ClaveÚnica.
3. ClaveÚnica vuelve a `CLAVE_UNICA_REDIRECT_URI`, que debe ser **`{API}/callback/claveunica`**.
4. El API redirige a `{BASE_URL}auth/callback?token=…&rut=…`. `BASE_URL` **lleva slash al final**.

En local, el client de ClaveÚnica tendría que tener registrado

`http://127.0.0.1:8000/callback/claveunica`

Si **no** está registrado (es lo habitual), usa el atajo del notebook. `RUT_ACTIVO` tiene que existir y estar activo en `cpat.usuarios`:

```bash
curl -s -X POST http://127.0.0.1:8000/auth/local \
  -H 'Content-Type: application/json' \
  -d '{"rut":"RUT_ACTIVO"}'
```

Solo funciona con `ENVIRONMENT=local` (o `dev` / `devel`). En el cluster es **404**. La web no tiene formulario para este POST: abre `http://localhost:3000/auth/callback?token=EL_TOKEN&rut=RUT_ACTIVO`. Ahí guarda la sesión y pide `GET /usuarios/{rut}`.

---

## 3. Arranque a mano (si no usas el script)

Redis en Docker y el API con Poetry, para que la VPN y el SSO de tu máquina lleguen a la base y a S3.

```bash
cd cpat-ms-backend-api
docker compose up -d cpat-redis
poetry install
# Windows: poetry run python -c "from waitress import serve; from backend.wsgi import application; serve(application, listen='0.0.0.0:8000')"
poetry run gunicorn --config docker/gunicorn_conf.py backend.wsgi:application
# API en http://127.0.0.1:8000   Swagger: http://127.0.0.1:8000/docs
```

Probar la base y S3 (sin imprimir datos de negocio):

```bash
poetry run python -c "from db_connector.connector import DbConnector
with DbConnector() as c:
    print('rds', c.execute('select 1 as ok').fetchone())"
poetry run python -c "import boto3; boto3.client('s3').head_bucket(Bucket='bucket-cpat-cert'); print('s3 ok')"
```

Workers (el mismo `.env`, la misma base y el mismo S3):

```bash
docker compose --profile workers up --build
```

---

## 4. Front en el notebook

```bash
cd cpat-front
cp .env.example .env
# ENV=local
# API_BASE=http://127.0.0.1:8000
# API_OAUTH=http://127.0.0.1:8000
yarn install
yarn dev
# http://localhost:3000
```

El login entra a la app → `/auth/forward` → `{API_OAUTH}/oauth`. Si usas `POST /auth/local`, abre `http://localhost:3000/auth/callback?token=EL_TOKEN&rut=RUT_ACTIVO` (sección 2 de la guía).

---

## 5. API en Docker (Compose de desarrollo)

El comentario de `docker-compose.yml` explica cada servicio, por qué Redis se reescribe dentro del contenedor, y cómo cortar.

```bash
docker compose up --build -d
# API + Redis. Swagger: http://127.0.0.1:8000/docs
docker compose --profile workers up --build -d   # + colas
docker compose down
```

El `.env` (fuera de git) es el mismo archivo que puede pasarte el equipo. Compose **reescribe** `REDIS_*` a `cpat-redis:6379` para que el contenedor no intente `127.0.0.1`.

Si el contenedor **no llega** a la base remota (la VPN está solo en tu máquina), vuelve al arranque de la sección 0 y deja solo Redis:

```bash
docker compose up -d cpat-redis
```

El Postgres de compose (`--profile local-postgres`) es una base **vacía** (solo `CREATE SCHEMA cpat`). No es cert y el login no encuentra un RUT.

---

## 6. Qué no hacer

- No copiar dumps de producción o cert al notebook ni a devel.
- No subir al git el `.env`, `scripts/env.local`, contraseñas, JWT ni llaves IAM.
- No reintroducir `scripts/materialize-cert-env.py` ni inventarios `.github/github-env-*.env`.
- No apuntar pytest a la base de trabajo ni al Postgres de compose.
- No abrir el grupo de seguridad de la base a internet.
- No importar la Aurora de devel: el código es el de siempre; los datos del notebook, si usas la remota, son de cert.

---

## 7. Ajustes que suelen faltar (checklist)

- [ ] Camino de todos los días: VPN + `scripts/env.local` con `DB_*` de cert + `--stack host-env-db`
- [ ] Base Docker (`--postgres local`, 127.0.0.1:5433): schema vacío; el login no encuentra un RUT
- [ ] S3: SSO o perfil del `.env` si vas a subir archivos
- [ ] `JWT_SECRET_KEY` en `scripts/env.local` (y `DB_*` si usas un Postgres propio)
- [ ] `BASE_URL` del API termina en `/` (si no, el redirect a `auth/callback` se pega al host)
- [ ] `CLAVE_UNICA_REDIRECT_URI` apunta al **API** (`…/callback/claveunica`), no a Nuxt
- [ ] En el front, `API_OAUTH` es el mismo host del API
- [ ] Redis local arriba (puerto del host **6380**)
- [ ] Swagger: `GET /docs` (no `/docs-spec`, salvo que te redirija). Si queda en blanco, no apagues Talisman: `backend/swagger_policy.py`.
