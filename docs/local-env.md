# Entorno local del API CPAT (cert)

El cluster **no usa access keys** de S3. Los pods asumen el rol IRSA `cpat-cert-api-s3` sobre `bucket-cpat-cert`. En el laptop se usa el mismo permiso vía **AWS SSO** (`ctw_cpat_cert`), no un IAM user nuevo.

## 1. Portal local (Postgres + Redis de compose)

Obligatorio: Docker, y este repo en la rama `cert`.

```bash
cd cpat-ms-backend-api
cp .env.example .env          # si aún no tienes .env
# Revisa la sección A: DB_HOST=cpat-postgres, JWT_SECRET_KEY=dev-local
docker compose up --build
```

API en `http://localhost:8010`. Health: `GET /health`.

Workers de reportes (cola `reportes`):

```bash
docker compose --profile workers up --build
```

Front: apunta `API_REPORTES` / `API_*` a `http://localhost:8010`. Login de desarrollo: `POST /auth/local` (solo si `ENVIRONMENT=local`).

### S3 desde el compose

No hace falta Terraform ni keys. En el host:

```bash
aws sso login --profile ctw_cpat_cert
```

Monta el directorio de SSO en los contenedores (añade esto a `docker-compose.yml` si vas a subir/bajar objetos):

```yaml
services:
  cpat-api:
    volumes:
      - ${HOME}/.aws:/root/.aws:ro
    environment:
      AWS_PROFILE: ctw_cpat_cert
      AWS_SDK_LOAD_CONFIG: "1"
      AWS_REGION: us-west-2
```

Lo mismo en `cpat-worker-reporte`. El perfil SSO de la cuenta cert ya puede hablar con `bucket-cpat-cert`. **No** se crean `AWS_ACCESS_KEY_ID` de larga vida (SGD §10).

## 2. Completar un `.env` con datos reales de cert

Los secretos viven en Secrets Manager y en GitHub Environment `cert`. Un script los baja a archivos **gitignored** (no los imprime):

```bash
aws sso login --profile ctw_cpat_cert
eval "$(aws configure export-credentials --profile ctw_cpat_cert --format env)"
export AWS_REGION=us-west-2
python3 scripts/materialize-cert-env.py
```

Escribe o actualiza:

| Archivo | Uso |
|---|---|
| `.github/github-env-cpat-api-cert.env` | Inventario 1:1 del Environment GH + Helm. Pegar en GH solo la sección `[GH]`. |
| `.env.cert.local` | Overlay para el laptop: RDS cert + S3 SSO + Redis local. |

Passwords que el script **no** puede leer (solo GH secrets): si `kubectl` está apuntando a `eks-cpat-cert-2026` las toma del ConfigMap del API. Si no, quedan en blanco y hay que copiarlas a mano desde GitHub → Environments → cert (no las pegues en el chat).

## 3. Laptop contra la base de cert

No es el modo por defecto. Hace falta:

1. VPN a la VPC compartida (`10.77.40.0/24`). El SG de RDS **no** se abre a `0.0.0.0/0`.
2. `aws sso login --profile ctw_cpat_cert`
3. Redis local: `docker compose up cpat-redis` (puerto host `6380`)
4. Arrancar el API **sin** el Postgres de compose, usando el overlay:

```bash
set -a
source .env.cert.local
set +a
# DB_HOST debe ser rds-cpat-cert.… y REDIS_HOST=127.0.0.1
poetry run gunicorn --config docker/gunicorn_conf.py cpat_api.wsgi:application
```

No mezcles `.env` (compose) y `.env.cert.local` en el mismo `docker compose up`: el hostname `cpat-postgres` y el RDS no son intercambiables.

SGD §10: no hagas dump/restore de cert hacia otro ambiente ni commits de estos archivos.

## 4. Qué no hacer

- Crear un IAM user “para devs” con access key. El SSO de la cuenta ya entra a S3.
- Poner `DB_PASS` / `JWT_SECRET_KEY` / `CLAVE_UNICA_CLIENT_SECRET` en git o en el chat.
- Apuntar pytest al RDS o al Postgres de compose (`live-data-safety`).
