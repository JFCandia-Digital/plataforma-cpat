# Flujo de despliegue del monorepo

Cómo llega un cambio de `main` a staging y, con una release, a production. El repositorio trabaja con trunk-based development: `main` es la única rama permanente. Toma como referencia `digital-gob-cl/poke-mono-release`.

> Documento en construcción: cada sección se completa a medida que se aplica el cambio correspondiente en `feat/monorepo`.

## Resumen

1. Todo cambio entra a `main` por pull request. El workflow `ci` tiene que pasar (`ci / ci-passed` es el check requerido).
2. Cada push a `main` despliega a staging solo lo que cambió: backend (API y workers) o frontend.
3. release-please acumula los commits en un PR de release por componente (`backend`, `frontend`). No despliega nada por sí solo.
4. Al mergear un PR de release se publica la release (`backend-vX.Y.Z` o `frontend-vX.Y.Z`). Ese merge es un push a `main`, así que staging se despliega como siempre, y production recibe la misma imagen después de una aprobación.

## Cómo se usa

**Un cambio cualquiera**

1. Rama corta desde `main`, commits con Conventional Commits (`feat(backend): …`, `fix(frontend): …`).
2. Pull request a `main`. Corre `ci`; cuando `ci-cpat / ci-passed` está verde y hay aprobación, se mergea.
3. El merge despliega a staging lo que cambió. No hay que hacer nada más.

**Publicar una versión en production**

1. release-please mantiene abiertos los PR `chore(main): release backend X.Y.Z` y `chore(main): release frontend X.Y.Z`, con el changelog acumulado.
2. Cuando se quiere liberar, se mergea el PR del componente.
3. Se crea la release; `release-deploy` espera el deploy a staging de ese commit y queda esperando aprobación.
4. Un reviewer de `production` aprueba en la ejecución del workflow (Actions → release-deploy → Review deployments).

**Volver a una versión anterior (rollback)**

Actions → release-deploy → Run workflow, con el tag anterior (por ejemplo `backend-v4.1.2`). Pide las mismas aprobaciones y despliega esa imagen, sin reconstruir.

**Redesplegar todo en staging**

Actions → deploy → Run workflow: despliega backend y frontend con el commit actual de `main`.

## Ambientes

| GitHub Environment | Se despliega | Aprobación | Values de Helm |
|---|---|---|---|
| `staging` | En cada push a `main` (lo que cambió) | No | `infra-ctw-cpat/staging/us-west-2/helm/` |
| `production` | Al publicarse una release | Sí (required reviewers) | `infra-ctw-cpat/production/us-west-2/helm/` |

## Imágenes y cuentas AWS

- Hay **un solo registro (ECR)**, en la cuenta de production `084771447689` (`infra-ctw-cpat/production/us-west-2/05_ecr`). Staging no tiene ECR propio.
- Los runners de staging viven en la cuenta `058264289404` y tienen permiso de push a ese ECR (`push_account_ids`).
- Por eso los dos Environments usan `AWS_ACCOUNT_ID=084771447689`: en `helm-deploy` esa variable es la cuenta dueña del registro, no la cuenta donde corre el job.
- Repositorios: `cpat/backend` (API y los cuatro workers) y `cpat/frontend`. Los anteriores `cpat/api` y `cpat/front` quedan hasta que sus imágenes ya no sirvan para un rollback.
- Tags: el SHA corto del commit (lo crea staging) y, para production, además la versión (`v4.1.3`) sobre el mismo digest. Production nunca reconstruye: encuentra la imagen que staging ya subió.

## Workflows

### `ci`

Archivo: `.github/workflows/ci.yaml`. Corre en cada pull request a `main`. No define los checks: llama al CI compartido de la organización, [`devsecopsWorkflows/.github/workflows/ci.yaml@v2`](https://github.com/digital-gob-cl/devsecopsWorkflows/blob/v2/.github/workflows/ci.yaml). Este repositorio solo aporta los archivos que ese CI lee.

| Check | Qué hace | Lo que lee de este repo |
|---|---|---|
| Commit Message Lint (Commitlint) | Valida cada commit del PR contra Conventional Commits | `commitlint.config.mjs` |
| Formatter & Linter | `ruff check .` y `ruff format --check .` desde la raíz | `ruff.toml` |
| Unit Tests | `just install-dev` y `just test-coverage` (el action ya instala Python 3.13, `just` y `uv`) | `justfile`, `backend/pyproject.toml`, `backend/uv.lock` |
| Vulnerability Scan (SCA) | Trivy sobre los archivos de dependencias; falla con cualquier CRITICAL o HIGH | `backend/uv.lock`, `frontend/yarn.lock`, `yarn.lock` |
| License Scan (SCA) | Trivy, licencias; falla con CRITICAL o HIGH | lo mismo |
| Secret Scan | Busca secretos en el repositorio | — |
| Static Code Analysis (SAST) | SonarQube Cloud (proyecto `digital-gob-cl_plataforma-cpat`) y su Quality Gate | — |

**`ci-cpat / ci-passed` es el único check requerido.** Falla si cualquiera de los anteriores falla o se cancela. Es el check que exige la protección de `main`.

Recetas del `justfile` para el CI:

- `install-dev`: `uv sync --no-install-package psycopg2` en `backend/` (incluye el grupo `dev`).
- `test-coverage`: `uv run --no-sync pytest --cov=. --cov-report=term-missing --cov-report=xml` en `backend/`. Deja `backend/coverage.xml` (ignorado por git).
- **psycopg2 en el CI.** En Linux el backend depende de `psycopg2`, que se compila y necesita `pg_config` (`libpq-dev`). El runner no lo tiene. Por eso el CI no instala `psycopg2` y usa `psycopg2-binary`, que está en el grupo `dev`. `--no-sync` evita que `uv run` intente instalarlo de nuevo. La imagen de producción no cambia: el Dockerfile instala sin el grupo `dev` y compila `psycopg2` (la imagen `python:3.13` trae `libpq-dev`).
- El frontend no tiene tests automatizados (no hay vitest ni jest en `frontend/package.json`), así que no entra en estas recetas.
- Cobertura actual del backend: 23 % (187 tests). El action compartido tiene un input `min-coverage: 80`, pero no lo aplica; este repositorio tampoco fija un mínimo por ahora.

### `deploy`

Archivo: `.github/workflows/deploy.yml`. Corre en cada push a `main` y a mano (`workflow_dispatch`). Despliega siempre a staging, sin aprobación.

1. `changes`: `detect-artifacts@v3` compara el push (`before..sha`) y devuelve las carpetas con `deploy.yaml` que cambiaron: `backend`, `frontend` o ambas. A mano devuelve las dos.
2. Según lo que cambió:

| Job | Corre si cambió | Despliega |
|---|---|---|
| `backend` | `backend` | `cpat-backend` (contexto `.`, `backend/deploy.yaml`) |
| `workers` (matriz de 4, después de `backend`) | `backend` | `cpat-worker-administracion`, `-auditoria`, `-caracterizacion`, `-reporte` |
| `frontend` | `frontend` | `cpat-frontend` (contexto `frontend`, `frontend/deploy.yaml`) |

Cada job llama a `helm-deploy.yml@v3` de `infra-ctw-github-actions`: construye la imagen con el SHA corto como tag (si no existe ya en ECR) y hace `helm upgrade` con los values de `infra-ctw-cpat/staging/us-west-2/helm/<servicio>-values.yaml`.

Decisiones:

- **Jobs explícitos, no la matriz genérica de poke.** En poke cada carpeta es un servicio. Aquí `backend` son cinco servicios con una sola imagen (`cpat/backend`) y su Dockerfile usa la raíz del repo como contexto. `detect-artifacts` solo decide qué cambió. `backend` construye la imagen; los workers la encuentran en ECR y no reconstruyen.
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

Archivo: `.github/workflows/release-deploy.yml`. Promueve a production la imagen que staging ya construyó. Nunca reconstruye.

Se dispara:

- **Solo**, cuando se publica una release (`release: published`), es decir, al mergear un PR de release.
- **A mano** (`workflow_dispatch`) con un tag, por ejemplo `backend-v4.1.2`: redespliega esa versión. Con un tag anterior es un rollback.

Pasos:

1. `resolve` lee el tag: `backend-v4.1.3` → servicio `backend`, versión `v4.1.3`. Busca el commit del tag y su SHA corto (8 caracteres, el mismo que usa `helm-deploy` para el tag de la imagen en staging).
2. Espera que el deploy a staging de ese commit (`deploy.yml`) termine bien. La release y el deploy a staging parten del mismo push, así que la imagen puede estar construyéndose. Revisa cada 20 segundos durante 30 minutos como máximo. Si el deploy falló o se canceló, se detiene: hay que volver a correrlo y, cuando esté verde, correr `release-deploy` a mano con el tag.
3. Promueve según el servicio:

| Job | Corre si el tag es | Promueve |
|---|---|---|
| `backend` | `backend-v*` | `cpat-backend` |
| `workers` (matriz de 4, después de `backend`) | `backend-v*` | `cpat-worker-*` |
| `frontend` | `frontend-v*` | `cpat-frontend` |

Cada job llama a `helm-deploy.yml@v3` con `environment: production`, `image-tag` (el SHA) e `image-alias-tag` (la versión). `helm-deploy` encuentra el SHA en ECR, no construye, agrega el tag `v4.1.3` al mismo digest y despliega con ese tag. Si `v4.1.3` ya existe apuntando a otra imagen, se niega a seguir.

Como el paso 2 exige que el deploy a staging haya terminado bien, y ese deploy solo existe si el cambio pasó CI (ver protección de `main`), a production llega solo código que pasó CI y que ya corre en staging.

**Aprobaciones.** El Environment `production` tiene required reviewers. GitHub pide una aprobación por cada job que nombra el Environment, y `helm-deploy` tiene dos por servicio (`setup` y `deploy`). Los jobs que esperan al mismo tiempo se aprueban juntos:

- Release de backend: primero `api` (dos aprobaciones, una por job), después los cuatro workers juntos (dos rondas más).
- Release de frontend: dos aprobaciones.

GitHub registra en Deployments quién aprobó y cuándo.

## Configuración de GitHub

No se configura desde el código. La hace alguien con permisos de administración del repositorio.

| Qué | Dónde | Por qué |
|---|---|---|
| Secreto `RELEASE_PLEASE_TOKEN` **de la organización**, compartido con `plataforma-cpat`. El token (PAT fine-grained o GitHub App) necesita escritura en contents y pull requests sobre este repositorio | Organización → Settings → Secrets and variables → Actions | Lo usa `release-please` para que la release dispare `release-deploy`. El workflow lo lee igual que un secreto del repositorio. |
| Environment `production`: required reviewers (por definir), sin auto-aprobación, refs permitidas `main` y tags `backend-v*` / `frontend-v*` | Settings → Environments | Es la aprobación antes de production. Los tags son necesarios porque el evento `release` corre sobre el tag. |
| Variables de `production`: `AWS_ACCOUNT_ID=084771447689`, `CLUSTER_NAMES={"us-west-2":"eks-cpat-production-us-west-2-2026"}`, `RUNNER_LABELS={"us-west-2":"cpat-production-us-west-2-2026"}`, `NAMESPACE=cpat`, `INFRA_REPO=digital-gob-cl/infra-ctw-cpat`, `TIMEOUT=10m` | Settings → Environments → production | Las lee `helm-deploy`. Salen de `infra-ctw-cpat/production/us-west-2` (`03_arc`, `04_namespaces`, `05_ecr`). |
| Environment `staging`: refs permitidas solo `main` | Settings → Environments → staging | Solo `main` despliega. |
| Secreto `CTW_INFRA_GITHUB_ACTIONS_TOKEN` de la organización (ya existe) | Organización | Lo usa `helm-deploy` para clonar los values de `infra-ctw-cpat`. `staging` y `production` usan el de la organización; ningún Environment tiene copia propia. |
| Protección de `main` (**obligatoria**): check requerido `ci-cpat / ci-passed`, rama al día con `main`, sin bypass para administradores, sin push directo | Settings → Branches (o Rules) | Es lo que garantiza que a staging (y después a production) llegue solo código que pasó CI. `deploy.yml` no vuelve a correr CI: confía en esta protección. Sin ella, la regla "staging solo si pasa CI" no se cumple. |

La protección se eligió en vez de correr CI otra vez dentro de `deploy.yml`: esa opción duplica CI en cada merge (minutos de espera por Sonar) y el workflow compartido está pensado para pull requests, no para push.

## Corte (cutover)

- `feat/monorepo` entra a `main` con un solo PR, mergeado con **merge commit** (no squash ni rebase). Así el commit de `bootstrap-sha` queda en la historia de `main`.
- **Orden:** primero se mergea el PR del monorepo y **después** se activa la protección de `main`. Ese PR no pasa el Quality Gate de Sonar (ver [Pendientes y decisiones](#pendientes-y-decisiones)); con la protección activa, el merge quedaría bloqueado.
- El merge del PR del monorepo es la única vez que se despliega a staging sin `ci-cpat / ci-passed` en verde.
- Pendiente: eliminar `docs/staging.md`. Registra la excepción del flujo anterior y queda reemplazado por este documento.

## Pendientes y decisiones

**Sonar en el PR del monorepo (excepción).** El Quality Gate de SonarQube Cloud evalúa el código nuevo del PR. Este PR mueve y reformatea con Prettier unos 250 archivos del frontend, así que Sonar trata casi todo el código existente como nuevo y le carga los problemas que ya tenía. Falla con:

- Cobertura 0 % (se exige ≥ 80 %): el job SAST no corre los tests y no recibe `coverage.xml`.
- Duplicación 9,8 % (se exige ≤ 3 %): en buena parte, los servicios del frontend (`frontend/services/**`), casi idénticos entre sí.
- Fiabilidad E (se exige A): bugs ya existentes, por ejemplo `font-size: 12` sin unidad en `AreaUploadFile.vue`.

Decisión: este PR no cambia la configuración de Sonar ni corrige ese código. Lo corrige el equipo de desarrollo después del corte. Mientras tanto, un PR que modifique archivos con problemas previos (por ejemplo `frontend/stores/record.store.js`) puede fallar en Sonar.

**Por definir:**

- Required reviewers del Environment `production`. El Environment ya existe (creado el 2026-11-11 con sus variables y refs permitidas), pero **sin reviewers no hay aprobación**: hasta definirlos, un `release-deploy` llega a production sin que nadie apruebe.
