# Laptop — un comando

Sin flags abre un menú: todo Docker, API en el host, tu Postgres, workers. No hay un único camino.

1. (Opcional) Copiá `env.local.example` → `env.local` si ya tenés `DB_*` o ClaveÚnica.
2. Levantá y elegí:

| Equipo | Comando |
|---|---|
| macOS Intel o Apple Silicon | `./scripts/dev-up.sh` o `python3 scripts/dev_up.py` |
| Linux Intel | `./scripts/dev-up.sh` o `python3 scripts/dev_up.py` |
| Windows Intel | `scripts\dev-up.cmd` o `py -3 scripts\dev_up.py` |

`--stack docker|host-local-db|host-env-db|docker-env-db|prepare` · `--workers` · `--postgres local|env` (atajo) · `--init` · `--check` · `--from ruta`.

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
| Red | Si el Postgres es remoto: VPN/red de esa base. S3: `aws sso login` del perfil que usen | igual | igual | igual |

Python **3.13** es el de `pyproject`. 3.14 puede no tener rueda de WeasyPrint.

Hoja de ruta: [docs/guia-del-desarrollador.md](../docs/guia-del-desarrollador.md). Mapa: [docs/mapa-del-sistema.md](../docs/mapa-del-sistema.md). Arranque: [docs/local-env.md](../docs/local-env.md).

Front (otro repo): `cpat-front` → `cp .env.example .env` → `yarn dev`. `API_OAUTH=http://127.0.0.1:8000`.

Stack Docker (mismo `.env` gitignored): `docker compose up --build -d` → http://127.0.0.1:8000/docs
