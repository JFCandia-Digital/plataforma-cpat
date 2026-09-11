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

Si llegas a esta rama: lee **[docs/cert-refactor.md](docs/cert-refactor.md)**. Está escrito para adaptarse al monolito, al login y al pipeline sin adivinar.

Push a `cert` dispara `.github/workflows/cpat-api-cert.yaml` (runner `ctw-cpat-cert`, namespace `cpat-cert`).  
Values en `helm/`. Secretos solo en el Environment `cert` de GitHub (no en git).
