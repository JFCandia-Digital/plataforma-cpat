# Laptop — un comando

Devel es la ley del código. Este script solo arma el entorno: Redis local, RDS y S3 de **cert**.

1. Copiá `env.local.example` → `env.local` y pegá el `.env` que te pasaron (`KEY=value`). No pegues un `kubectl describe` de devel.
2. Levantá:

| Equipo | Comando |
|---|---|
| macOS Intel o Apple Silicon | `./scripts/dev-up.sh` o `python3 scripts/dev_up.py` |
| Linux Intel | `./scripts/dev-up.sh` o `python3 scripts/dev_up.py` |
| Windows Intel | `scripts\dev-up.cmd` o `py -3 scripts\dev_up.py` |

Flags útiles: `--init` crea `env.local` · `--check` valida y no arranca el API · `--from ruta` si el archivo no está en `scripts/env.local` · `--no-redis` si Docker no aplica.

`scripts/env.local` está gitignored. El script no imprime secretos.

## Qué hace falta en la máquina

| | Windows Intel | Linux Intel | macOS Intel | macOS Apple Silicon (M) |
|---|---|---|---|---|
| Python | 3.13 de python.org, tildá PATH | 3.13 (deadsnakes / pyenv) | `brew install python@3.13` | igual; Homebrew es nativo arm64 |
| Poetry | [instalador oficial](https://python-poetry.org/docs/#installation) | igual | igual | igual |
| Docker | Docker Desktop | engine + plugin compose | Docker Desktop | Docker Desktop (imagen Redis `7-alpine` multi-arch; **no** fijar `platform: linux/amd64`) |
| WeasyPrint (sistema) | [docs oficiales](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html) | `libpango-1.0-0 libpangocairo-1.0-0 libgdk-pixbuf-2.0-0` | `brew install pango gdk-pixbuf libffi` | igual |
| Postgres driver | `psycopg2-binary` (pyproject `win32`) | `psycopg2` | `psycopg2-binary` | `psycopg2-binary` |
| API process | **waitress** (gunicorn no hace fork) | gunicorn | gunicorn | gunicorn |
| Red | VPN `10.77.40.0/24` + `aws sso login --profile ctw_cpat_cert` | igual | igual | igual |

Python **3.13** es el de `pyproject`. 3.14 puede no tener rueda de WeasyPrint.

Detalle del producto y deltas vs devel: [docs/devel-es-la-ley.md](../docs/devel-es-la-ley.md).

Front (otro repo): `cpat-front` → `cp .env.example .env` → `yarn dev`. `API_OAUTH=http://127.0.0.1:8000`.

Stack Docker (mismo `.env` gitignored): `docker compose up --build -d` → http://127.0.0.1:8000/docs
