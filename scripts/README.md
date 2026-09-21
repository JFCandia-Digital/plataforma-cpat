# Notebook — un comando

Sin flags abre un menú: todo en Docker, API en tu máquina, tu Postgres, workers. No hay un único camino: eliges el que te acomode.

1. (Opcional) Copia `env.local.example` a `env.local` si ya tienes `DB_*` o datos de ClaveÚnica.
2. Levanta y elige:

| Equipo | Comando |
|---|---|
| macOS Intel o Apple Silicon | `./scripts/dev-up.sh` o `python3 scripts/dev_up.py` |
| Linux Intel | `./scripts/dev-up.sh` o `python3 scripts/dev_up.py` |
| Windows Intel | `scripts\dev-up.cmd` o `py -3 scripts\dev_up.py` |

`--stack docker|host-local-db|host-env-db|docker-env-db|prepare` · `--workers` · `--postgres local|env` (atajo) · `--init` · `--check` · `--from ruta`.

`scripts/env.local` está fuera de git. El script no imprime secretos.

## Qué hace falta en la máquina

| | Windows Intel | Linux Intel | macOS Intel | macOS Apple Silicon (M) |
|---|---|---|---|---|
| Python | 3.13 de python.org, marca la opción PATH | 3.13 (deadsnakes / pyenv) | `brew install python@3.13` | igual; Homebrew es nativo arm64 |
| Poetry | [instalador oficial](https://python-poetry.org/docs/#installation) | igual | igual | igual |
| Docker | Docker Desktop | engine + plugin compose | Docker Desktop | Docker Desktop (imagen Redis `7-alpine` multi-arch; **no** fijar `platform: linux/amd64`) |
| WeasyPrint (sistema) | [docs oficiales](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html) | `libpango-1.0-0 libpangocairo-1.0-0 libgdk-pixbuf-2.0-0` | `brew install pango gdk-pixbuf libffi` | igual |
| Driver de Postgres | `psycopg2-binary` (pyproject `win32`) | `psycopg2` | `psycopg2-binary` | `psycopg2-binary` |
| Proceso del API | **waitress** (gunicorn no hace fork) | gunicorn | gunicorn | gunicorn |
| Red | Si el Postgres es remoto: VPN o red de esa base. S3: `aws sso login` del perfil que usen | igual | igual | igual |

Python **3.13** es el de `pyproject`. 3.14 puede no tener rueda de WeasyPrint.

Hoja de ruta: [docs/guia-del-desarrollador.md](../docs/guia-del-desarrollador.md). Atlas: [docs/mapa-del-sistema.md](../docs/mapa-del-sistema.md). Arranque: [docs/local-env.md](../docs/local-env.md).

Front (otro repositorio): `cpat-front` → `cp .env.example .env` → `yarn dev`. `API_OAUTH=http://127.0.0.1:8000`.

Stack Docker (el mismo `.env`, fuera de git): `docker compose up --build -d` → http://127.0.0.1:8000/docs
