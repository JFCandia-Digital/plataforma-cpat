# CPAT API

Un proceso Flask: autenticación, administración, caracterización, contenidos, transacciones, reportes, auditoría.

Para entender el sistema: **[docs/mapa-del-sistema.md](docs/mapa-del-sistema.md)**. Arranque: **[docs/local-env.md](docs/local-env.md)**.

```
backend/
  app.py              # create_app — blueprints de negocio + autenticacion
  auth_local.py       # POST /auth/local (solo ENVIRONMENT=local|dev|devel)
  wsgi.py
  worker.py           # RQ (WORKER_MODULE)
  modules/
    autenticacion/    # GET /oauth · GET /callback/claveunica · POST /refresh
    administracion/
    auditoria/
    caracterizacion/
    contenido/
    migracion/
    reporte/
    transaccion/
  workers/
libs/                 # db, jwt, claveunica, log-connector, …
scripts/dev_up.py     # un comando para levantar en el laptop
Dockerfile
docker-compose.yml
pyproject.toml
```

## Mañana, en el laptop

El `.env` **no va a git**. Un comando, un menú (Docker, API en el host, tu Postgres, workers):

| Equipo | Comando |
|---|---|
| macOS / Linux | `./scripts/dev-up.sh` |
| Windows | `scripts\dev-up.cmd` |

Atajos si no querés el menú:

```bash
./scripts/dev-up.sh --stack docker              # Redis + Postgres + API
./scripts/dev-up.sh --stack host-local-db       # API en el host, DB Docker
./scripts/dev-up.sh --stack host-env-db         # tu Postgres (DB_* en .env)
./scripts/dev-up.sh --stack docker --workers    # lo mismo + RQ
```

Detalle: **[docs/local-env.md](docs/local-env.md)** · **[scripts/README.md](scripts/README.md)**.

Swagger: http://127.0.0.1:8000/docs  
Login: el de devel, `GET /oauth`. Atajo de laptop si ClaveÚnica no tiene localhost: `POST /auth/local`.

Front: en `cpat-front`, `API_BASE` y `API_OAUTH` = `http://127.0.0.1:8000`, `yarn dev`.

## Login (contrato devel)

```
SPA  GET {API}/oauth
API  → ClaveÚnica
CU   GET {API}/callback/claveunica     (CLAVE_UNICA_REDIRECT_URI)
API  → {BASE_URL}auth/callback?token=&rut=
SPA  guarda token + rut
```

`BASE_URL` **debe terminar en `/`**. Swagger: `GET /docs` (OpenAPI `GET /openapi.json`).

## Cert (cluster)

[docs/cert-refactor.md](docs/cert-refactor.md) · [docs/smoke.md](docs/smoke.md)

Push a `cert` → `.github/workflows/cpat-api-cert.yaml`. Secretos en el Environment `cert` de GitHub (no en git).

Panel: https://cpat.cert.digital.gob.cl/_smoke

## Variables

Usadas: `.env.example` sección A y `helm/values-cpat-api-cert.yaml`.  
Deprecadas (no copiarlas): sección B de `.env.example` (`CU_*`, `REDIRECT*`, `LOG_CONFIG`, `DOMAIN_API`, `POST /auth/login|refresh|verify`, etc.).
