# CPAT API

Un proceso Flask en el puerto **8000**: autenticación, administración, caracterización, contenidos, transacciones, reportes y auditoría. La rama de trabajo es `cert`.

El arranque local es `docker compose`, con el `.env` de cada persona en la raíz. El repositorio no trae un script que escriba ese archivo.

El front vive en `frontend/`, misma rama.

## Commits

Los mensajes siguen [Conventional Commits](https://www.conventionalcommits.org/): `tipo: descripción`, por ejemplo `feat: exporta reportes en PDF`, `fix: corrige desfase en autenticación` o `chore: actualiza dependencias`. De ahí sale la versión y el `CHANGELOG.md` (release-please).

- Corre `poetry install && poetry run pre-commit install` una vez: activa los hooks de [pre-commit](https://pre-commit.com/) (`.pre-commit-config.yaml`).
  - Al hacer commit: espacios y fin de archivo, YAML/JSON/TOML válidos, conflictos sin resolver, archivos grandes, llaves privadas y secretos (gitleaks), y Ruff (`ruff check --fix` y `ruff format`) sobre el Python.
  - En el mensaje: commitlint rechaza los que no cumplen el formato.
  - Para revisar todo el repo: `poetry run pre-commit run --all-files`.
- Los PR a `cert` se integran con *squash merge*; el workflow `commitlint` valida que el título del PR cumpla el formato y, si no cumple, lo reemplaza por el de un commit del PR (prioridad: breaking > `feat` > `fix` > `perf` > el resto).
