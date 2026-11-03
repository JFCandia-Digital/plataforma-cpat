# pre-staging

Esta rama despliega a staging con `helm-deploy` de `infra-ctw-github-actions` en `@v3`.
No trae `cpat-api-cert.yaml` ni `cpat-front-cert.yaml`. Esos workflows siguen en la rama `cert`, que es la que los ejecuta.

## Qué corre

Un push a `pre-staging` construye `cpat/api` y `cpat/front` y los instala en staging.
Los cuatro workers usan la imagen del API ya construida.

Para llevar esa misma imagen a production, correr el workflow `release-deploy`
con el nombre del servicio y el SHA corto. No recompila.

## Qué queda fuera a propósito

- No hay CI de calidad en el pipeline. Cert tampoco lo corre.
- `CODEOWNERS` sigue comentado: faltan los equipos reales.
- No hay `dependabot.yml` ni plantilla de pull request.
- OpenTelemetry queda apagado hasta que el agente esté instalado en el clúster.
- El checkout de `infra-ctw-cpat` en el deploy usa `CTW_INFRA_GITHUB_ACTIONS_TOKEN`. Si ese token no ve el repo, Helm no llega a correr.
- Los values de Helm de cert (`infra/helm/*-cert.yaml`) no están en esta rama. Siguen en `cert`. Staging lee `infra-ctw-cpat`, `staging/us-west-2/helm/`.

## Deuda frente al §2.2 de los Lineamientos

El §2.2 pide una sola rama permanente (`main`), pull request, CI verde, una aprobación humana y protección de rama (sin push directo ni force-push). Esta rama no cumple eso:

- `pre-staging` es una segunda rama permanente y el deploy sale con un push directo, sin pull request ni aprobación.
- No hay un check de CI exigido antes de ese push.
- Release-please de `pre-staging` abre un PR, pero el deploy no lo espera.
- La protección de rama del §2.2 está descrita para `main`. Aquí no está aplicada a `pre-staging`.

Es una excepción de esta noche para ver staging. No es el flujo que el lineamiento pide para `main`.
