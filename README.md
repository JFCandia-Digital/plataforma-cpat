# CPAT API

Un proceso Flask: autenticación, administración, caracterización, contenidos, transacciones, reportes y auditoría.

Entrada al código: **[docs/guia-del-desarrollador.md](docs/guia-del-desarrollador.md)**.  
Si venías de varios microservicios: **[docs/bienvenida.md](docs/bienvenida.md)** (un API en el puerto 8000).  
Atlas del producto: **[docs/mapa-del-sistema.md](docs/mapa-del-sistema.md)** (un paso por dibujo). Arranque en el notebook: **[docs/local-env.md](docs/local-env.md)**.

```
backend/modules/      # lo que antes vivía en projects/<modulo>/<modulo>/
    autenticacion/    # GET /oauth · GET /callback/claveunica · POST /refresh
    administracion/
    auditoria/
    caracterizacion/
    contenido/
    migracion/
    reporte/
    transaccion/
  workers/
libs/                 # base, JWT, ClaveÚnica, logs
scripts/dev_up.py     # un comando para levantar el ambiente en el notebook
Dockerfile
docker-compose.yml
pyproject.toml
```

## En el notebook

El `.env` **no va a git**. Un comando abre un menú (Docker, API en tu máquina, tu Postgres, workers):

| Equipo | Comando |
|---|---|
| macOS / Linux | `./scripts/dev-up.sh` |
| Windows | `scripts\dev-up.cmd` |

Atajos si no quieres el menú:

```bash
./scripts/dev-up.sh --stack docker              # Redis + Postgres + API
./scripts/dev-up.sh --stack host-local-db       # API en tu máquina, base Docker
./scripts/dev-up.sh --stack host-env-db         # tu Postgres (DB_* en el .env)
./scripts/dev-up.sh --stack docker --workers    # lo mismo + colas
```

Detalle: **[docs/local-env.md](docs/local-env.md)** · **[scripts/README.md](scripts/README.md)**.

Swagger: http://127.0.0.1:8000/docs  
Login: `GET /oauth` (ClaveÚnica). Atajo en el notebook si ClaveÚnica no tiene localhost: `POST /auth/local`.

Front: en `cpat-front`, `API_BASE` y `API_OAUTH` = `http://127.0.0.1:8000`, `yarn dev`.

## Login

```
Aplicación web  GET {API}/oauth
API             → ClaveÚnica
ClaveÚnica      GET {API}/callback/claveunica     (CLAVE_UNICA_REDIRECT_URI)
API             → {BASE_URL}auth/callback?token=&rut=
Aplicación web  guarda token y rut
```

`BASE_URL` **debe terminar en `/`**. Swagger: `GET /docs` (OpenAPI en `GET /openapi.json`).

## Cert (cluster)

Cómo está armado el ambiente: [docs/cert-refactor.md](docs/cert-refactor.md).

El workflow `.github/workflows/cpat-api-cert.yaml` corre si el push a `cert` toca `backend/`, `libs/`, `helm/`, `docker/`, `Dockerfile` o `pyproject.toml`. Un cambio solo de docs, scripts o `docker-compose.yml` no redespliega. También se puede lanzar a mano (Run workflow). Las claves viven en el Environment `cert` de GitHub, no en el git.

## Variables

Las que se usan: `.env.example` sección A y `helm/values-cpat-api-cert.yaml`.  
Las que ya no se copian: sección B de `.env.example` (`CU_*`, `REDIRECT*`, `LOG_CONFIG`, `DOMAIN_API`, `POST /auth/login`, etc.).
