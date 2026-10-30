# CPAT API

Un proceso Flask en el puerto **8000**: autenticación, administración, caracterización, contenidos, transacciones, reportes y auditoría. La rama de trabajo es `cert`.

El arranque local es `docker compose`, con el `.env` de cada persona en la raíz. El repositorio no trae un script que escriba ese archivo.

El front vive en `frontend/`, misma rama.

## Commits

Los mensajes siguen [Conventional Commits](https://www.conventionalcommits.org/): `tipo: descripción`, por ejemplo `feat: exporta reportes en PDF`, `fix: corrige desfase en autenticación` o `chore: actualiza dependencias`. De ahí sale la versión y el `CHANGELOG.md` (release-please).

- Corre `yarn install` una vez en la raíz: activa el hook `commit-msg`, que rechaza los mensajes que no cumplen.
- Los PR a `cert` se integran con *squash merge*; el workflow `commitlint` valida que el título del PR cumpla el formato.
