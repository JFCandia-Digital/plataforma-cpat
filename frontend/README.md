# CPAT front

La aplicación web (Nuxt 4 / Vue 3). No habla con ClaveÚnica: llama a `/oauth` (mismo host; en local, vía el proxy de `yarn dev`) y el API hace el resto.

Para levantar toda la plataforma (API, workers, API pública y front) usa `just dev` desde la raíz del monorepo; ver el [README principal](../README.md). Para correr solo el front:

```bash
cp env .env      # opcional
yarn install --frozen-lockfile   # o: just front-install
yarn dev                         # o: just front-dev
```

En Windows, en lugar de `cp`: `copy env .env`.

Queda en http://localhost:3000. Necesitas Node.js 22 o 24 LTS y Yarn (`corepack enable`). El API tiene que estar arriba en `http://localhost:8000`: `yarn dev` reenvía las rutas relativas a `API_DEV_PROXY`, que vale `http://localhost:8000` por defecto (`nuxt.config.ts`). La plantilla de variables es `env`; no hay `.env.example`. En el notebook las trazas quedan apagadas (`OTEL_SDK_DISABLED=true`). En cert el navegador las manda a `/otlp` y nginx las reenvía a Alloy.
