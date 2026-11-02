# pre-staging

Esta rama despliega a staging con `helm-deploy` de `infra-ctw-github-actions` en `@v3`.
Los workflows de cert no cambian.

## Qué corre

Un push a `pre-staging` construye `cpat/api` y `cpat/front` y los instala en staging.
Los cuatro workers usan la imagen del API ya construida.

Para llevar esa misma imagen a production, correr el workflow `release-deploy`
con el nombre del servicio y el SHA corto. No recompila.

## Qué queda fuera a propósito

- El `Dockerfile` del API no declara usuario. Cambiarlo reescribe la imagen de cert si se mezcla con esa rama.
- No hay CI de calidad en el pipeline. Cert tampoco lo corre.
- Release-please sigue versionando el repo entero hacia `cert`. No hay tag por componente.
- `CODEOWNERS` sigue comentado: faltan los equipos reales.
- No hay `dependabot.yml` ni plantilla de pull request.
- Redis dentro del clúster no lo crea este workflow. Valkey está apagado en la infra hasta que la app hable TLS.
- El Ingress de staging y production está apagado hasta tener el dominio de prueba.
- OpenTelemetry queda apagado hasta que el agente esté instalado en el clúster.
