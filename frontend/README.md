# CPAT front

La aplicación web (Nuxt 3). No habla con ClaveÚnica: llama a `/oauth` (mismo host; en local, vía el proxy de `yarn dev`) y el API hace el resto. La rama de trabajo es `cert`.

```bash
git checkout cert
cp .env.example .env
yarn install
yarn dev
```

En Windows, en lugar de `cp`: `copy .env.example .env`.

Queda en http://localhost:3000. Necesitas Node.js 18 y Yarn. `.env.example` ya deja todas las `API_*` en `http://127.0.0.1:8000`. En el notebook las trazas quedan apagadas (`OTEL_SDK_DISABLED=true`). En cert el navegador las manda a `/otlp` y nginx las reenvía a Alloy.
