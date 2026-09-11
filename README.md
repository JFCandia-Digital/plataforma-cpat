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

**Historia, decisiones y diagramas:** [docs/cert-refactor.md](docs/cert-refactor.md).

Push a `cert` → `.github/workflows/cpat-api-cert.yaml` (runner `ctw-cpat-cert`, `common-helm-chart`, ECR `cpat-cert-api`, namespace `cpat-cert`).

Values: `helm/values-cpat-api-cert.yaml` y `helm/values-cpat-api-worker-cert.yaml`.  
Variables de Environment `cert`: AWS/cluster/ingress, `DB_*`, `JWT_SECRET_KEY`, `CLAVE_UNICA_CLIENT_ID`, `CLAVE_UNICA_CLIENT_SECRET`.  
Secret de repo: `CTW_INFRA_GITHUB_ACTIONS_TOKEN`.
