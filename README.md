# CPAT API

Un proceso Flask en el puerto **8000**: autenticación, administración, caracterización, contenidos, transacciones, reportes y auditoría. La rama de trabajo es `cert`.

El arranque local es `docker compose`, con el `.env` de cada persona en la raíz. El repositorio no trae un script que escriba ese archivo.

El front vive en `frontend/`, misma rama.

## Comandos

Los comandos frecuentes están en el `justfile`. Instala [just](https://just.systems/) (`brew install just`) y corre `just` para ver la lista.

- `just dev`: levanta todo (API, Redis, workers y front) contra la base del `.env`. Ctrl+C detiene el front; `just down`, el resto.
- `just setup`: dependencias de Poetry y yarn, y los hooks de pre-commit.
- `just up` / `just up-workers` / `just up-postgres`: levanta el compose (con workers, o contra el Postgres local en 5433). `just down` lo baja.
- `just test`, `just lint`, `just check`: tests, Ruff y todos los hooks.
- `just migrate`: aplica las migraciones con `apply.py` dentro de `cpat-api`. `just migration "mensaje"` crea una revisión.
- `just front-dev`: el front en modo desarrollo.

## Commits

Los mensajes siguen [Conventional Commits](https://www.conventionalcommits.org/): `tipo: descripción`, por ejemplo `feat: exporta reportes en PDF`, `fix: corrige desfase en autenticación` o `chore: actualiza dependencias`. De ahí sale la versión y el `CHANGELOG.md` (release-please).

- Corre `just setup` una vez: activa los hooks de [pre-commit](https://pre-commit.com/) (`.pre-commit-config.yaml`).
  - Al hacer commit: espacios y fin de archivo, YAML/JSON/TOML válidos, conflictos sin resolver, archivos grandes, llaves privadas y secretos (gitleaks), y Ruff (`ruff check --fix` y `ruff format`) sobre el Python.
  - En el mensaje: commitlint rechaza los que no cumplen el formato.
  - Para revisar todo el repo: `just check`.
- Los PR a `cert` se integran con *squash merge*; el workflow `commitlint` valida que el título del PR cumpla el formato y, si no cumple, lo reemplaza por el de un commit del PR (prioridad: breaking > `feat` > `fix` > `perf` > el resto).
