# Entorno local del API CPAT (cert)

Hay **tres** archivos gitignored. No los subas a git ni los pegues en el chat.

| Archivo | Uso |
|---|---|
| `.github/github-env-cpat-api-cert.env` | Inventario 1:1 del Environment GH + Helm de **cert**. |
| `.github/github-env-cpat-api-local.env` | Gemelo para **docker compose** en el laptop (Postgres/Redis locales + keys S3). |
| `.env.cert.local` | Overlay laptop → RDS cert (VPN). No es compose. |

## 1. Portal local (Postgres + Redis de compose)

```bash
cd cpat-ms-backend-api
cp .github/github-env-cpat-api-local.env .env
docker compose up --build
# workers de reportes:
docker compose --profile workers up
```

API en `http://localhost:8010`. Login de desarrollo: `POST /auth/local` (`ENVIRONMENT=local`).

Si el inventario local aún no existe:

```bash
aws sso login --profile ctw_cpat_cert
eval "$(aws configure export-credentials --profile ctw_cpat_cert --format env)"
export AWS_REGION=us-west-2
python3 scripts/materialize-cert-env.py
```

### S3 para tu compañero (compose, sin SSO)

El cluster sigue con IRSA. Para el laptop hay un IAM user `cpat-cert-local-s3` (solo `bucket-cpat-cert`). Las access keys están en:

- Secrets Manager `cpat-cert/local-s3`
- el archivo `.github/github-env-cpat-api-local.env` (`AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY`)

Pásale **ese archivo** (1Password / canal interno), no el de cert (ese trae RDS/JWT/ClaveÚnica). Él:

```bash
cp .github/github-env-cpat-api-local.env .env
docker compose up --build
```

No hace falta `~/.aws` ni `AWS_PROFILE`. IaC: `ctw-cpat-cert/4_s3/cpat-cert/local_s3_user.tf`.

## 2. Completar el inventario de cert (RDS / JWT)

```bash
aws sso login --profile ctw_cpat_cert
eval "$(aws configure export-credentials --profile ctw_cpat_cert --format env)"
export AWS_REGION=us-west-2
python3 scripts/materialize-cert-env.py
```

Eso refresca cert env, overlay RDS y el inventario local compose.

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

- Crear un IAM user extra ni rotar keys a ciegas. El de compose ya está: `cpat-cert-local-s3` (TF + SM). No pegar keys en git/chat.
- Poner `DB_PASS` / `JWT_SECRET_KEY` / `CLAVE_UNICA_CLIENT_SECRET` / `AWS_SECRET_ACCESS_KEY` en git o en el chat.
- Apuntar pytest al RDS o al Postgres de compose (`live-data-safety`).
