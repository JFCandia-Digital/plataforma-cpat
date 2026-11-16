# Excepción: rama `staging`

Registro de la excepción de esta rama, con los campos del [§21](https://github.com/digital-gob-cl/dev-handbook/blob/main/docs/21-excepciones.md) de la guía técnica. El estándar de ramas es el [§2.2 de los lineamientos](https://github.com/digital-gob-cl/wiki-sgd/blob/main/lineamientos-sgd-2026.md). No es el flujo de `main`.

## Estándar que no se cumple

- Lineamientos §2.2: `main` es la única rama permanente. Todo cambio entra por pull request, con CI verde, al menos una aprobación humana y protección de rama.
- Lineamientos §2.3: el repositorio debe aceptar solo merge commits.
- Lineamientos §4.2: el despliegue de un monorepo corre solo sobre el artefacto que cambió.
- Guía §14: el despliegue es reproducible desde el commit, con rollback. Guía §23: la excepción tiene que estar aprobada antes de production.

## Alcance y motivo

La rama `staging` despliega el monorepo a staging para ver el ambiente, mientras `cert` sigue atendiendo con el flujo anterior. El motivo es no mezclar ese despliegue con la rama que hoy sirve cert.

## Riesgo

Un push directo publica en staging sin revisión ni CI. La rama puede divergir de `cert`. El repositorio todavía permite squash y rebase. El deploy no filtra paths: cualquier push reconstruye API y front.

## Controles

- Cert no se despliega desde aquí. Su rama sigue siendo la por defecto y conserva sus workflows y sus values.
- Production no se publica sola. `release-deploy.yml` promueve una imagen que staging ya construyó y pide el Environment `production`.
- Los values de Helm no están en este repo. El job `deploy` de `helm-deploy.yml@v3` los clona de `digital-gob-cl/infra-ctw-cpat`, `staging/us-west-2/helm/`, con `CTW_INFRA_GITHUB_ACTIONS_TOKEN`.

## Responsable y aprobación

Responsable del levantamiento: Esteban. La guía §21 pide la aprobación de Plataforma para una excepción de despliegue. Esa aprobación no está registrada.

## Vencimiento

2026-12-03, la misma fecha en que vence el PAT temporal del Environment `staging`. Ahí se cierra, se renueva o se convierte en un cambio del estándar.

## Plan para volver al estándar

1. `deploy.yml` pasa a dispararse en `main`, como en `ra-backend`.
2. Se elimina `staging`.
3. Cert deja `cpat-api-cert.yaml` y `cpat-front-cert.yaml` cuando pase a `helm-deploy@v3`.
4. El repositorio deja solo el merge commit.
5. El deploy filtra por artefacto (`detect-artifacts`, lineamientos §4.2).
6. `CODEOWNERS` nombra equipos reales (lineamientos §4.3). Hoy está comentado.
7. El PAT temporal se borra cuando el token común, o una GitHub App de la org, pueda leer `infra-ctw-cpat`.

## Qué hay en esta rama

| Se queda | Por qué |
|---|---|
| `deploy.yml` | Llama a `helm-deploy.yml@v3`. |
| `release-deploy.yml` | Promueve a production sin reconstruir. |
| `release-please.yaml`, `commitlint.yaml` | Versión y título del PR. |
| `backend/deploy.yaml`, `frontend/deploy.yaml`, `backend/deploy/workers/*.yaml` | El contrato que lee el workflow. |
| `justfile` | Lo pide el lineamiento §4.1. |

| No está, y sigue en `cert` | Por qué no va aquí |
|---|---|
| `cpat-api-cert.yaml`, `cpat-front-cert.yaml` | Despliegue viejo. Un push a `cert` lee el archivo de esa rama. |
| `infra/helm/values-cpat-*-cert.yaml` | Esos workflows los copian al instalar. Staging no los lee. |
| `frontend/.env.cert` | Tokens del build viejo del front. `dotenv.config()` no lo carga solo. |
| `docs/NOTAS-CERT.md` | Bitácora del empaque de cert. |

Se revisó el árbol y no se borró código de dominio que solo contiene la palabra cert: `backend/modules/caracterizacion/actions/certificates.py`, el CSV de certificados y las migraciones. Tampoco `release-please-config.json` ni `.release-please-manifest.json`: el workflow todavía elige el archivo según la rama, y en `staging` usa los archivos `*-staging`.

## Qué repetir al levantar production

Nada de esto se parcheó en el clúster. Lo que no está en git hay que hacerlo de nuevo, con valores de production:

1. Environment `production` en el repo de la app, con `AWS_ACCOUNT_ID`, `RUNNER_LABELS`, `CLUSTER_NAMES`, `INFRA_REPO` y `NAMESPACE`.
2. Lectura de `infra-ctw-cpat`. Hoy el Environment `staging` tiene un PAT fine-grained temporal (solo ese repo, Contents y Metadata en lectura, vence el 2026-12-03) que tapa al secreto de la org. El de la org no incluye este repo. Production, si no tiene el suyo, vuelve a recibir 404 en el checkout. Salida: friveroscl suma el repo al token común, o una GitHub App de la org. Después, `gh secret delete CTW_INFRA_GITHUB_ACTIONS_TOKEN --env staging --repo digital-gob-cl/cpat-ms-backend-api` y revocar el PAT.
3. GitHub App de ARC en el secreto que crea `03_arc`. El primer id de la app de staging respondió 404 y se reemplazó.
4. Certificado ACM del hostname. En staging lo crea Terraform (`30_apps/certs.tf`, con su validación en la zona y adjunto al listener del ALB). El ARN también va en los values (`certificate-arn`).
5. Valores de `claveunica`, `email`, `gestor` y `rnt`, y un JWT nuevo. Terraform crea el secreto. No se copian los de staging.
6. Delegación NS de la zona en el padre `gobcl.digital` (cuenta legacy, por CLI). La zona sí está en `00_eks_foundation`. El padre no está en ningún repo.

El nombre de staging es `staging.cpat.gobcl.digital` (el único; `cpat.staging.digital.gob.cl` se eliminó el 2026-11-16). Su zona, el alias A del ápice hacia el ALB interno y su certificado están en `main` de `infra-ctw-cpat` (`00_eks_foundation` y `30_apps`). Es un alias A, no un CNAME: el nombre es el ápice de la zona y Route 53 ya tiene NS y SOA.
