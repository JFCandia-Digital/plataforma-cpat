# CPAT front

La aplicación web (Nuxt 3). No habla con ClaveÚnica: llama a `/oauth` (mismo host; en local, vía el proxy de `yarn dev`) y el API hace el resto. La rama de trabajo es `cert`.

Primero el API, con la guía `cpat-ms-backend-api/docs/guia-del-desarrollador.md`:

```bash
python3 scripts/dev_up.py --stack host-env-db
```

Después, acá:

```bash
git checkout cert
cp .env.example .env
yarn install
yarn dev
```

En Windows, en lugar de `cp`: `copy .env.example .env`. El API, en Windows: `py -3 scripts\dev_up.py --stack host-env-db`. En Linux y en macOS (Intel o Apple Silicon) vale el `python3` de arriba; si en macOS `python3` es el del sistema, usa `python3.13`.

Queda en http://localhost:3000. Necesitas Node.js 18 y Yarn. `.env.example` ya deja todas las `API_*` en `http://127.0.0.1:8000`. En el notebook las trazas quedan apagadas (`OTEL_SDK_DISABLED=true`). En cert el navegador las manda a `/otlp` y nginx las reenvía a Alloy.
