# CPAT API

Un proyecto, un paquete, un Docker. El negocio es el de **devel**: autenticación, administración, caracterización, contenidos, transacciones, reportes, auditoría. Cert solo empaqueta (un Flask, un host, sin Envoy).

Leé primero **[docs/devel-es-la-ley.md](docs/devel-es-la-ley.md)** — extractos comparativos y los únicos deltas justificados.

Para entender el sistema (actores, casos de uso, secuencias, flujos): **[docs/mapa-del-sistema.md](docs/mapa-del-sistema.md)**.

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

El `.env` **no va a git**. Copiá la plantilla y completá secretos (o usá el archivo que te pasen):

```bash
cp .env.example .env
# JWT_SECRET_KEY. DB_* solo si ya tenés un Postgres.
docker compose up --build -d
# http://127.0.0.1:8000/docs
```

Postgres de este repo: `./scripts/dev-up.sh --postgres local`  
Postgres que ya corre: completá `DB_*` en `.env` y `./scripts/dev-up.sh --postgres env`

Si el contenedor no llega al RDS (VPN), API en el host:

| Equipo | Comando |
|---|---|
| macOS Intel / Apple Silicon | `./scripts/dev-up.sh` |
| Linux Intel | `./scripts/dev-up.sh` |
| Windows Intel | `scripts\dev-up.cmd` |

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
