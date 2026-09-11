# CPAT API

Un proyecto, un paquete, un Docker. Auth + negocio en el mismo Flask.

```
cpat_api/
  app.py              # create_app — registra todos los blueprints
  auth.py             # /auth/login /refresh /verify
  wsgi.py
  worker.py           # RQ (WORKER_MODULE)
  modules/
    administracion/
    auditoria/
    autenticacion/    # oauth legacy
    caracterizacion/
    contenido/
    migracion/
    reporte/
    transaccion/
  workers/
libs/                 # paquetes compartidos (db, jwt, claveunica, …)
Dockerfile
docker-compose.yml
pyproject.toml
```

```bash
cp .env.example .env
docker compose build
docker compose up
# workers RQ: docker compose --profile workers up
```

Front: `API_BASE=http://127.0.0.1:8000` y `API_AUTH` al mismo host.

## Cert

Push a `cert` → `.github/workflows/cert.yml` (runner `cpat-cert-runner`, OIDC, ECR `cpat-api-cert`, Helm `helm/cpat-api`).

Variables en GitHub Environment `cert` (no secretos). Secretos en un Secret de K8s (`EXISTING_SECRET`, p. ej. `cpat-api-secrets`) que monta el pod.
