# Plataforma CPAT

Monorepo de la plataforma CPAT de la Secretaría de Gobierno Digital (SGD). Contiene el backend de servicios y workers, la API pública y la interfaz de usuario.

* **Backend (`backend/`):** API Flask en el puerto **8000** (autenticación, administración, caracterización, transacciones, auditoría) y workers RQ de procesamiento asíncrono.
* **API pública (`public-api/`):** API FastAPI de solo lectura en el puerto **8001**, sin autenticación, con los registros, transacciones y preguntas del catálogo bajo licencia CC BY 4.0. Documentación en http://localhost:8001/docs; ver su [README](public-api/README.md).
* **Frontend (`frontend/`):** Aplicación Nuxt 4 / Vue 3 en el puerto **3000** (en desarrollo con proxy automático hacia el API).

El arranque local completo se realiza con `docker compose`, leyendo el `.env` correspondiente en la raíz.

---

## Requisitos previos

* [Docker](https://www.docker.com/) y Docker Compose.
* [just](https://just.systems/): `brew install just`
* [uv](https://docs.astral.sh/uv/): `brew install uv`
* [Node.js](https://nodejs.org/) (v22 LTS o v24 LTS) y [Yarn](https://yarnpkg.com/): `corepack enable`

---

## Primer arranque

1. Copia las variables de entorno: `cp .env.example .env`. Pide al equipo, por un canal privado, `JWT_SECRET_KEY`, las credenciales `DB_*`, las de ClaveÚnica y las llaves de AWS.
2. Instala las dependencias y los hooks: `just setup`.
3. Levanta todo: `just dev`. El front queda en http://localhost:3000, el API en http://localhost:8000 y la API pública en http://localhost:8001 (documentación en `/docs`). La base es la que define `DB_HOST` en el `.env` (para el RDS de cert necesitas VPN).
4. Si prefieres una base local vacía: `just up-postgres`, luego `just migrate` y después `just front-dev`.
5. Login sin ClaveÚnica (solo con `ENVIRONMENT=local`), con un RUT activo en `cpat.usuarios`:
   ```bash
   curl -X POST localhost:8000/auth/local -H 'Content-Type: application/json' -d '{"rut":"12345678"}'
   ```
6. Para detener: Ctrl+C detiene el front y `just down` baja los contenedores (los volúmenes se mantienen).

---

## Comandos frecuentes (`just`)

El ciclo de vida del monorepo está estandarizado en el `justfile`. Ejecuta `just` para ver la lista completa.

### Inicialización
* `just setup`: Instala dependencias del backend con `uv`, del front con `yarn`, y activa los hooks de `pre-commit`.

### Desarrollo local
* `just dev`: Levanta API, Redis, workers y la API pública en Docker, espera a que las dos APIs respondan y arranca el frontend con HMR. Usa la base definida en el `.env` (no levanta Postgres local).
* `just up`: Levanta API y Redis en segundo plano. `just up-workers` agrega los workers.
* `just up-all`: Levanta API, Redis, workers y la API pública, sin el front.
* `just up-postgres`: Levanta API y Redis contra un Postgres local vacío (host `5433`, usuario `cpat`, clave `cpat_local`; sin workers). Luego corre `just migrate`.
* `just down`: Baja todos los contenedores (incluye workers, API pública y Postgres local; los volúmenes se mantienen).
* `just ps`: Muestra el estado de los contenedores.
* `just front-dev`: Ejecuta únicamente el frontend en modo desarrollo.
* `just logs [servicio]`: Sigue los logs en tiempo real (ej. `just logs cpat-backend`).

### Calidad y pruebas
* `just test`: Ejecuta la suite de pruebas del backend con `uv run pytest`.
* `just lint`: Revisa errores y sintaxis en Python con Ruff.
* `just fmt`: Formatea automáticamente el código Python con Ruff.
* `just front-fmt`: Formatea automáticamente el código del frontend con Prettier.
* `just front-check`: Valida que el frontend cumpla el formato de Prettier sin modificar archivos.
* `just check`: Ejecuta todos los hooks de `pre-commit` sobre el monorepo completo (Ruff, Prettier, Gitleaks, etc.).
* QA institucional (Playwright, skill `qa-institucional`):
  * Staging, solo lectura: `npx --yes tsx .claude/skills/qa-institucional/scripts/healthcheck.ts` y `npm --prefix qa test`.
  * Local / shift-left: levanta `:3000`, `:8000` y `:8001`, corre `npx --yes tsx .claude/skills/qa-institucional/scripts/healthcheck.ts qa.config.local.json` y `npm --prefix qa run test:local`.
  * Auth local: define `QA_TEST_RUT` en la terminal con el cuerpo de 8 dígitos de `cpat.usuarios.rut` (sin DV; nunca de producción). No lo pegues en tickets ni reportes.
  * Reportes: `npm --prefix qa run report:dev` y `npm --prefix qa run report:html`.
  * En Windows, si `just` falla por `sh`, usa `npm --prefix qa ...` y `cd frontend && npm run dev`.

### API pública
* `just public-api-up`: Levanta solo la API pública en http://localhost:8001.
* `just public-api-test`: Tests unitarios y de contrato. `just public-api-test-integration` corre los de integración contra un Postgres desechable.
* `just public-api-drift`, `just public-api-typecheck`, `just public-api-openapi`, `just public-api-spectral` y `just public-api-audit`: ver el [README de la API pública](public-api/README.md).

### Base de datos y migraciones
* `just migrate`: Aplica las revisiones de Alembic pendientes en la base de datos.
* `just migration "mensaje"`: Genera un nuevo archivo de migración Alembic.
* `just db-current`: Muestra la revisión de base de datos actual.

---

## Commits y Versionamiento

Los mensajes de commit siguen [Conventional Commits](https://www.conventionalcommits.org/): `tipo(scope): descripción`.
* **Scopes válidos:** `backend`, `frontend`, `public-api`, `infra`, `root`, `deps`, `ci`.
* **Ejemplos:**
  * `feat(backend): exporta reportes en PDF`
  * `fix(frontend): corrige validación de formulario de usuarios`
  * `style(frontend): aplica formato prettier`
  * `chore(deps): actualiza dependencias de uv`

El versionamiento y los changelogs se gestionan de forma multi-componente mediante **Release-Please**. Cada componente (`backend/`, `frontend/` y `public-api/`) versiona de forma independiente.
