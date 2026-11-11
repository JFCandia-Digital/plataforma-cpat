# Flujo de despliegue del monorepo

Cómo llega un cambio de `main` a staging y, con una release, a production. El repositorio trabaja con trunk-based development: `main` es la única rama permanente. Toma como referencia `digital-gob-cl/poke-mono-release`.

> Documento en construcción: cada sección se completa a medida que se aplica el cambio correspondiente en `feat/monorepo`.

## Resumen

1. Todo cambio entra a `main` por pull request. El workflow `ci` tiene que pasar (`ci / ci-passed` es el check requerido).
2. Cada push a `main` despliega a staging solo lo que cambió: backend (API y workers) o frontend.
3. release-please acumula los commits en un PR de release por componente (`backend`, `frontend`). No despliega nada por sí solo.
4. Al mergear un PR de release se publica la release (`backend-vX.Y.Z` o `frontend-vX.Y.Z`). Ese merge es un push a `main`, así que staging se despliega como siempre, y production recibe la misma imagen después de una aprobación.

## Ambientes

| GitHub Environment | Se despliega | Aprobación | Values de Helm |
|---|---|---|---|
| `staging` | En cada push a `main` (lo que cambió) | No | `infra-ctw-cpat/staging/us-west-2/helm/` |
| `production` | Al publicarse una release | Sí (required reviewers) | `infra-ctw-cpat/production/us-west-2/helm/` |

## Imágenes y cuentas AWS

- Hay **un solo registro (ECR)**, en la cuenta de production `084771447689` (`infra-ctw-cpat/production/us-west-2/05_ecr`). Staging no tiene ECR propio.
- Los runners de staging viven en la cuenta `058264289404` y tienen permiso de push a ese ECR (`push_account_ids`).
- Por eso los dos Environments usan `AWS_ACCOUNT_ID=084771447689`: en `helm-deploy` esa variable es la cuenta dueña del registro, no la cuenta donde corre el job.
- Repositorios: `cpat/api` (API y los cuatro workers) y `cpat/front`.
- Tags: el SHA corto del commit (lo crea staging) y, para production, además la versión (`v4.1.3`) sobre el mismo digest. Production nunca reconstruye: encuentra la imagen que staging ya subió.

## Workflows

### `ci`

_Pendiente._

### `deploy`

Archivo: `.github/workflows/deploy.yml`. Corre en cada push a `main` y a mano (`workflow_dispatch`). Despliega siempre a staging, sin aprobación.

1. `changes`: `detect-artifacts@v3` compara el push (`before..sha`) y devuelve las carpetas con `deploy.yaml` que cambiaron: `backend`, `frontend` o ambas. A mano devuelve las dos.
2. Según lo que cambió:

| Job | Corre si cambió | Despliega |
|---|---|---|
| `api` | `backend` | `cpat-api` (contexto `.`, `backend/deploy.yaml`) |
| `workers` (matriz de 4, después de `api`) | `backend` | `cpat-worker-administracion`, `-auditoria`, `-caracterizacion`, `-reporte` |
| `front` | `frontend` | `cpat-front` (contexto `frontend`, `frontend/deploy.yaml`) |

Cada job llama a `helm-deploy.yml@v3` de `infra-ctw-github-actions`: construye la imagen con el SHA corto como tag (si no existe ya en ECR) y hace `helm upgrade` con los values de `infra-ctw-cpat/staging/us-west-2/helm/<servicio>-values.yaml`.

Decisiones:

- **Jobs explícitos, no la matriz genérica de poke.** En poke cada carpeta es un servicio. Aquí `backend` son cinco servicios con una sola imagen (`cpat/api`) y su Dockerfile usa la raíz del repo como contexto. `detect-artifacts` solo decide qué cambió. `api` construye la imagen; los workers la encuentran en ECR y no reconstruyen.
- **Un cambio solo en la raíz no despliega nada** (`justfile`, `ruff.toml`, `docs/`, workflows): no entra en ninguna imagen.
- **Sin `concurrency`.** Con concurrency, GitHub deja una ejecución corriendo y una sola en espera: una tercera cancela la que esperaba. Como `detect-artifacts` mira solo el diff de cada push, los cambios de la cancelada no llegarían a staging, y si era un commit de release, `release-deploy` se detendría. Sin concurrency, dos `helm upgrade` cruzados del mismo servicio hacen fallar al segundo a la vista, y se vuelve a correr.
- **"Solo si pasa CI"** no se controla aquí: lo garantiza la protección de `main`, que exige `ci / ci-passed` antes de mergear.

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
