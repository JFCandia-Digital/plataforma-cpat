# Entorno local del API CPAT (cert)

El código es **devel**. Los datos del laptop son **cert**:

- **RDS cert** (Postgres) — VPN
- **S3** `bucket-cpat-cert` — AWS SSO
- **Redis** en el laptop (solo cache / colas)

Mapa del producto y deltas justificados: **[devel-es-la-ley.md](devel-es-la-ley.md)**.

No hay script que “materialice” un `.env` desde AWS. Pegá el `.env` que te pasaron en `scripts/env.local` (gitignored). SGD §10: no dumps de cert/prod ni commits de secretos.

---

## 0. Un comando (recomendado)

**Opción A — Docker (Redis + API)**

```bash
cd cpat-ms-backend-api
cp .env.example .env          # gitignored; acá van los secretos
# completá DB_PASS, JWT_SECRET_KEY, CLAVE_UNICA_*
docker compose up --build -d
# http://127.0.0.1:8000/docs
```

**Opción B — API en el host** (si el contenedor no llega al RDS por la VPN):

```bash
cd cpat-ms-backend-api
cp scripts/env.local.example scripts/env.local
# pegá KEY=value (DB_PASS, JWT_SECRET_KEY, CLAVE_UNICA_* de cert)
./scripts/dev-up.sh          # Mac / Linux
scripts\dev-up.cmd           # Windows Intel
```

Tabla por SO (Python 3.13, Poetry, Docker, WeasyPrint, waitress en Windows): **[scripts/README.md](../scripts/README.md)**.

`--check` valida Redis/RDS y no arranca el API. `--init` crea `env.local` vacío. No pegues un `kubectl describe` de devel: el script lo rechaza.

---

## 1. Una vez en la máquina

1. VPN a la VPC compartida (`10.77.40.0/24`). Sin VPN el RDS no responde. El SG **no** se abre a `0.0.0.0/0`.
2. AWS SSO:

```bash
aws sso login --profile ctw_cpat_cert
eval "$(aws configure export-credentials --profile ctw_cpat_cert --format env)"
export AWS_REGION=us-west-2
export AWS_PAGER=""
```

3. Python **3.13** + Poetry en este repo + Node/Yarn en `cpat-front`.
4. Docker Desktop (o engine + compose) para Redis.

---

## 2. Completar el `.env` (si no te pasaron uno)

| Variable | Dónde salen | Notas |
|---|---|---|
| `DB_PASS` | Secrets Manager `rds-cpat-cert/user=app_cpat_cert` (campo password) | Usuario `app_cpat_cert` |
| `JWT_SECRET_KEY` | GitHub Environment `cert` **o** ConfigMap `cpat-api` en `cpat-cert` | Tiene que ser **el mismo** que el cluster si vas a mezclar tokens |
| `CLAVE_UNICA_CLIENT_ID` / `_SECRET` | GitHub Environment `cert` | Mismo client que el cluster |
| `AWS_PROFILE` | `ctw_cpat_cert` | boto3 usa SSO. **No** pongas `AWS_ACCESS_KEY_ID` en el archivo |

Comandos útiles (el output tiene secretos: no lo pegues en el chat ni en git):

```bash
aws secretsmanager get-secret-value \
  --secret-id 'rds-cpat-cert/user=app_cpat_cert' \
  --profile ctw_cpat_cert --region us-west-2 \
  --query SecretString --output text
```

JWT del cluster (si tenés kubeconfig del runner/SSO):

```bash
kubectl -n cpat-cert get cm cpat-api -o jsonpath='{.data.JWT_SECRET_KEY}'
```

El script traduce aliases del módulo autenticacion (`CU_*` → `CLAVE_UNICA_*`, `DB_PASSWORD` → `DB_PASS`), pone Redis en `127.0.0.1:6380`, `ENVIRONMENT=local`, `FORCE_HTTPS=false` y el slash de `BASE_URL`.

### ClaveÚnica en el laptop

El módulo `autenticacion` (el de devel) hace:

1. Front → `GET {API}/oauth`
2. API → ClaveÚnica
3. ClaveÚnica → `CLAVE_UNICA_REDIRECT_URI` = **`{API}/callback/claveunica`**
4. API → `{BASE_URL}auth/callback?token=…&rut=…`  (`BASE_URL` **con slash final**)

En local eso implica que el client de ClaveÚnica tenga registrado

`http://127.0.0.1:8000/callback/claveunica`

Si **no** está registrado (lo habitual), usá el atajo de laptop:

```bash
curl -s -X POST http://127.0.0.1:8000/auth/local \
  -H 'Content-Type: application/json' \
  -d '{"rut":"44444444"}'
```

Solo funciona con `ENVIRONMENT=local` (o `dev`/`devel`). En el cluster cert es **404**. Pegá `token` y `rut` en el SPA o en las cabeceras.

---

## 3. Arranque a mano (si no usás el script)

Redis en Docker, API con Poetry, para que la VPN y el SSO del host lleguen a RDS y S3.

```bash
cd cpat-ms-backend-api
docker compose up -d cpat-redis
poetry install
# Windows: poetry run python -c "from waitress import serve; from backend.wsgi import application; serve(application, listen='0.0.0.0:8000')"
poetry run gunicorn --config docker/gunicorn_conf.py backend.wsgi:application
# API en http://127.0.0.1:8000   Swagger: http://127.0.0.1:8000/docs
```

Probar RDS y S3 (sin imprimir datos de negocio):

```bash
poetry run python -c "from db_connector.connector import DbConnector
with DbConnector() as c:
    print('rds', c.execute('select 1 as ok').fetchone())"
poetry run python -c "import boto3; boto3.client('s3').head_bucket(Bucket='bucket-cpat-cert'); print('s3 ok')"
```

Workers (mismo `.env`, mismas RDS/S3):

```bash
docker compose --profile workers up --build
```

---

## 4. Front en el laptop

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

Login: entra a la app → `/auth/forward` → `{API_OAUTH}/oauth`.

---

## 5. API en Docker (Compose de desarrollo)

Todo el comentario de `docker-compose.yml` está en español: qué servicio es, por qué Redis se pisa adentro del contenedor, y cómo cortar.

```bash
docker compose up --build -d
# API + Redis. Swagger: http://127.0.0.1:8000/docs
docker compose --profile workers up --build -d   # + colas RQ
docker compose down
```

El `.env` (gitignored) es el mismo archivo que te puede pasar el equipo. Compose **pisa** `REDIS_*` a `cpat-redis:6379` para que el contenedor no intente `127.0.0.1`.

Si el contenedor **no llega** al RDS (VPN solo en el host), volvé al arranque del §0 opción B (`scripts/dev_up.py`) y dejá solo Redis:

```bash
docker compose up -d cpat-redis
```

Postgres de compose (`--profile local-postgres`) es una base **vacía**. No es cert. El equipo no la usa.

---

## 6. Qué no hacer

- No copiar dumps de prod/cert al laptop ni a devel.
- No commitear `.env`, `scripts/env.local`, passwords, JWT ni keys de IAM.
- No reintroducir `scripts/materialize-cert-env.py` ni inventarios `.github/github-env-*.env`.
- No apuntar pytest al RDS ni al Postgres de compose (`live-data-safety`).
- No abrir el security group de RDS a internet.
- No importar Aurora devel: el código es devel; los datos del laptop son cert.

---

## 7. Ajustes que suelen faltar (checklist)

- [ ] VPN conectada; el script hace TCP al `DB_HOST` (o `nc -vz rds-cpat-cert.cvkeeokq0jg3.us-west-2.rds.amazonaws.com 5432`)
- [ ] `aws sso login --profile ctw_cpat_cert` vigente
- [ ] `DB_PASS` y `JWT_SECRET_KEY` en `scripts/env.local`
- [ ] `BASE_URL` del API termina en `/` (si no, el redirect a `auth/callback` se pega al host)
- [ ] `CLAVE_UNICA_REDIRECT_URI` apunta al **API** (`…/callback/claveunica`), no al Nuxt
- [ ] Front `API_OAUTH` = mismo host del API
- [ ] Redis local arriba (puerto host **6380**)
- [ ] Swagger: `GET /docs` (no `/docs-spec` salvo que te redirija). Si queda en blanco, `docs/devel-es-la-ley.md` § Swagger — no apagues Talisman.
