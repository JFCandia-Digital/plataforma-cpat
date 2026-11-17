# Plataforma CPAT

Monorepo de la plataforma CPAT de la Secretaría de Gobierno Digital (SGD). Contiene tanto el backend de servicios y workers como la interfaz de usuario.

* **Backend (`backend/`):** API Flask en el puerto **8000** (autenticación, administración, caracterización, transacciones, auditoría) y workers RQ de procesamiento asíncrono.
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
3. Levanta todo: `just dev`. El front queda en http://localhost:3000 y el API en http://localhost:8000. La base es la que define `DB_HOST` en el `.env` (para el RDS de cert necesitas VPN).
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
* `just dev`: Levanta API, Redis y workers en Docker, espera a que el API responda y arranca el frontend con HMR. Usa la base definida en el `.env` (no levanta Postgres local).
* `just up`: Levanta API y Redis en segundo plano. `just up-workers` agrega los workers.
* `just up-postgres`: Levanta API y Redis contra un Postgres local vacío (host `5433`, usuario `cpat`, clave `cpat_local`; sin workers). Luego corre `just migrate`.
* `just down`: Baja todos los contenedores (incluye workers y Postgres local; los volúmenes se mantienen).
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

### Base de datos y migraciones
* `just migrate`: Aplica las revisiones de Alembic pendientes en la base de datos.
* `just migration "mensaje"`: Genera un nuevo archivo de migración Alembic.
* `just db-current`: Muestra la revisión de base de datos actual.

---

## Commits y Versionamiento

Los mensajes de commit siguen [Conventional Commits](https://www.conventionalcommits.org/): `tipo(scope): descripción`.
* **Scopes válidos:** `backend`, `frontend`, `infra`, `root`, `deps`, `ci`.
* **Ejemplos:**
  * `feat(backend): exporta reportes en PDF`
  * `fix(frontend): corrige validación de formulario de usuarios`
  * `style(frontend): aplica formato prettier`
  * `chore(deps): actualiza dependencias de uv`

El versionamiento y los changelogs se gestionan de forma multi-componente mediante **Release-Please**. Cada componente (`backend/` y `frontend/`) versiona de forma independiente.
