# Flujo de despliegue del monorepo

Cómo llega un cambio de `main` a staging y, con una release, a production. El repositorio trabaja con trunk-based development: `main` es la única rama permanente. Toma como referencia `digital-gob-cl/poke-mono-release`.

> Documento en construcción: cada sección se completa a medida que se aplica el cambio correspondiente en `feat/monorepo`.

## Resumen

1. Todo cambio entra a `main` por pull request. El workflow `ci` tiene que pasar (`ci / ci-passed` es el check requerido).
2. Cada push a `main` despliega a staging solo lo que cambió: backend (API y workers) o frontend.
3. release-please acumula los commits en un PR de release por componente (`backend`, `frontend`). No despliega nada por sí solo.
4. Al mergear un PR de release se publica la release (`backend-vX.Y.Z` o `frontend-vX.Y.Z`). Ese merge es un push a `main`, así que staging se despliega como siempre, y production recibe la misma imagen después de una aprobación.

## Ambientes

_Pendiente._

## Imágenes y cuentas AWS

_Pendiente._

## Workflows

### `ci`

_Pendiente._

### `deploy`

_Pendiente._

### `release-please`

Archivo: `.github/workflows/release-please.yaml`. Corre en cada push a `main`.

- Mantiene un PR de release por componente (`separate-pull-requests: true`): uno para `backend` y otro para `frontend`. Cada PR acumula los commits que tocan su carpeta hasta que alguien lo mergea. Mientras no se mergee, no pasa nada.
- La versión sale de los commits (Conventional Commits): `fix` sube el patch, `feat` el minor. Por eso commitlint importa: un tipo o un scope mal puesto cambia la versión o deja el cambio fuera de la release.
- Al mergear el PR de release se crea el tag `backend-vX.Y.Z` o `frontend-vX.Y.Z` y su GitHub Release. Esa release es la que dispara `release-deploy`.
- Archivos que lee y actualiza:
  - `release-please-config.json`: componentes, secciones del changelog en español y `bootstrap-sha`.
  - `.release-please-manifest.json`: la versión actual de cada componente.
  - `backend/pyproject.toml` (release type `python`) y `frontend/package.json` (release type `node`): la versión dentro de cada artefacto.
  - `backend/CHANGELOG.md` y `frontend/CHANGELOG.md`.
- Usa el secreto `RELEASE_PLEASE_TOKEN`, no el `GITHUB_TOKEN` por defecto. GitHub no dispara workflows a partir de eventos creados con el token por defecto, así que con él `release-deploy` nunca correría.

**Punto de partida (`bootstrap-sha`).** Las releases anteriores usaban tags sin componente (`v4.1.2`). release-please busca `backend-v4.1.2` y `frontend-v4.1.2`, que no existen. Sin un punto de partida leería toda la historia del repositorio. `bootstrap-sha` apunta a `4bd9419` (la punta de `feat/monorepo` al iniciar este trabajo): la primera release incluye solo los commits posteriores. Después de la primera release ya no se usa y se puede quitar. Requiere que `feat/monorepo` entre a `main` con merge commit (ver [Corte](#corte-cutover)).

Las dos versiones parten en `4.1.2`, igual que el manifest.

### `release-deploy`

_Pendiente._

## Configuración de GitHub

No se configura desde el código. La hace alguien con permisos de administración del repositorio.

| Qué | Dónde | Por qué |
|---|---|---|
| Secreto `RELEASE_PLEASE_TOKEN` (PAT o GitHub App con permisos de escritura en contents y pull requests) | Settings → Secrets and variables → Actions | Lo usa `release-please` para que la release dispare `release-deploy`. |

## Corte (cutover)

- `feat/monorepo` entra a `main` con un solo PR, mergeado con **merge commit** (no squash ni rebase). Así el commit de `bootstrap-sha` queda en la historia de `main`.

## Pendientes y decisiones

_Pendiente._
