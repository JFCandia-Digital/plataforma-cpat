# Cert · CPAT API

Rama `cert` de este repo. Corre en `eks-cpat-cert-2026`, namespace `cpat-cert`.

| | |
|---|---|
| URL | https://cpat.cert.digital.gob.cl |
| Imagen | ECR `cpat-cert-api`, un tag para API y workers |
| Infra (VPC, EKS, RDS, ECR) | repo `infra-ctw-cpat` |
| Secretos | GitHub Environment `cert`. No van a git. |

No hay Envoy, WAF ni CloudFront. TLS y rutas: ALB del Ingress `cpat-cert-external`.

```mermaid
flowchart LR
  Front --> ALB[ALB]
  ALB --> API[cpat-api]
  ALB --> Front
  API --> PG[(Postgres)]
  API --> RD[Redis]
  W[workers RQ] --> RD
  W --> PG
```

---

## Código

Un paquete Flask: `cpat_api`. El negocio está en `modules/`. Auth del SPA en `cpat_api/auth.py`.

| Proceso | Comando |
|---|---|
| API | gunicorn, puerto 8000 (`cpat_api.wsgi`) |
| Worker | `python -m cpat_api.worker` |

`WORKER_MODULE` solo admite `administracion`, `auditoria`, `caracterizacion`, `reporte`. Si la variable existe vacía, el proceso sale: `getenv` no aplica el default.

Local: `docker compose up` (API en `:8010`). Colas: `docker compose --profile workers up`.  
Variables: `.env.example` + `docs/local-env.md`. Overlay cert (RDS, gitignored): `python3 scripts/materialize-cert-env.py`.  
`POST /auth/local` responde solo si `ENVIRONMENT` es `local`, `dev` o `devel`. En cert es 404.

---

## Login

ClaveÚnica debe devolver a **esta** URL, en las tres puntas (front `LOGIN_URI`, registro en ClaveÚnica, API `REDIRECT_URL` / `CLAVE_UNICA_REDIRECT_URI`):

`https://cpat.cert.digital.gob.cl/callback/claveunica`

Esa ruta es el SPA (`pages/callback/claveunica`). El front hace `POST /auth/login` con `{code, state}`. El API canjea el code con el mismo `redirect_uri`, sin volver a encodearlo.

```mermaid
sequenceDiagram
  actor U as Usuario
  participant SPA as Front
  participant ALB as ALB
  participant CU as ClaveUnica
  participant API as API

  U->>SPA: Entra
  SPA->>CU: authorize, redirect_uri /callback/claveunica
  CU->>ALB: GET /callback/claveunica
  ALB->>SPA: pagina Vue
  SPA->>API: POST /auth/login
  API->>CU: canje del code
  CU-->>API: token
  API-->>SPA: token y rut
```

El Ingress de la API no publica `/callback` ni `/auth` como Prefix: la vuelta de ClaveÚnica la atiende el front. En la API solo quedan `/auth/login`, `/auth/refresh`, `/auth/verify`, `/auth/local`.

---

## Un host, dos Ingress

Mismo `group.name` (`cpat-cert`). Gana el `group.order` más bajo si dos Prefix se pisan.

| | order | paths |
|---|---|---|
| Smoke | 15 | `/_smoke` (informe visual del contrato) |
| API | 20 | `/health`, `/ready`, `/docs`, `/docs-spec` (Swagger UI en `/docs-spec/docs`), `/auth/login|refresh|verify|local`, negocio (`/usuarios`, `/transacciones`, `/auditoria`, `/grupos`, `/carga-masiva`, `/tareas-programadas`, `/integracion`, `/superset`, `/proceso`, `/estado-cumplimiento`, `/envio_notificacion`, …) |
| Front | 100 | `/` (incluye `/callback/claveunica`) |

No publicar `/callback` en el Ingress del API: ClaveÚnica debe caer en el SPA.

IRSA: ServiceAccount `cpat-api` → rol `cpat-cert-api-s3` sobre `bucket-cpat-cert`. Workers y `cpat-smoke` reusan esa SA.

El front no puede ir en order 10 con `/`: tapa `/health` y el callback.

Dentro del pod la API habla HTTP. El ALB termina TLS. `FORCE_HTTPS` va en `false`; si no, Talisman redirige `/health` y el pod no queda Ready.

El workflow hace UPSERT del A-record al hostname del Ingress. Un apply de `7_route53` con el alias del NLB viejo puede pisar ese registro.

---

## Deploy

Push a `cert` (paths del workflow) o `workflow_dispatch`. Runner `ctw-cpat-cert`. Chart: `common-helm-chart` (repo `infra-ctw-github-actions`). Este repo solo aporta values.

```mermaid
flowchart TD
  A[Valida Environment] --> B[Imagen a ECR]
  B --> C[Rellena tokens en Helm]
  C --> D[Copia chart de workers]
  D --> E[Redis]
  E --> F[API]
  F --> G[DNS al ALB]
  G --> H[Cuatro workers]
  H --> I[cpat-smoke]
  I --> J[contrato in-cluster]
  J --> K[contrato ALB]
```

`install-chart` aplana el chart y le pone los values de la API. Redis y workers se instalan **antes** de eso / desde la copia `worker-chart`. Después del flatten esa carpeta ya no sirve para workers (mezcla sondas HTTP de gunicorn con `exec` de RQ; Helm lo rechaza).

### Qué interpola GitHub y qué no

En values, `#{NOMBRE}#` lo llena `replace-tokens` con una Variable del Environment. Si la Variable no existe, el campo queda **vacío** y el job puede seguir.

Van por token: cuenta/región/ECR/cluster, Ingress, `DB_*`, `JWT_SECRET_KEY`, client de ClaveÚnica.

Van escritos en el YAML: callback, URLs de ClaveÚnica, Redis `redis:6379`, buckets `bucket-cpat-cert`, `http://cpat-api:8000`.

Secret del repo (no Variable): `CTW_INFRA_GITHUB_ACTIONS_TOKEN`, para clonar el chart.

Redis: release `redis` en el mismo namespace, `helm/values-cpat-redis-cert.yaml`. Borrarlo tira cache y colas; el próximo job puede recrear el proceso, no los jobs perdidos.

---

## Workers

Cuatro releases: `cpat-api-worker-{administracion,auditoria,caracterizacion,reporte}`.

| Release | WORKER_MODULE | cola |
|---|---|---|
| administracion | administracion | administracion_process |
| auditoria | auditoria | auditoria |
| caracterizacion | caracterizacion | rnt_integracion |
| reporte | reporte | reportes |

Worker reporte: 2Gi request / 4Gi limit (pandas+xlsx del consolidado de transacciones). El resto: 512Mi / 1Gi. Timeout RQ: `REPORT_JOB_TIMEOUT_HEAVY=3600` para CT/CAPF/INST.

En el YAML de workers los huecos son `__WORKER_NAME__`, `__WORKER_MODULE__`, `__QUEUE_NAME__`. Los sustituye `sed` en el workflow, no GitHub. Un token de interpolación para el módulo lo deja vacío y el pod entra en CrashLoop.

Sondas del worker: `exec` (`true`). RQ no escucha HTTP.

Borrar el pod no arregla un ConfigMap mal: el Deployment crea otro igual. Si Helm queda `pending-install`, hay que soltar el release (el workflow lo intenta).

---

## Contrato (`cpat-smoke`)

Guía para leer el panel (pestañas, marcas, JSON editable, 400 de schema vs campo ausente): **[docs/smoke.md](smoke.md)**.

Informe: https://cpat.cert.digital.gob.cl/_smoke

Release persistente `cpat-smoke` (misma imagen, `python -m cpat_api.smoke --idle`). El workflow hace `kubectl exec` in-cluster y `--public-only` contra el ALB.

| Pestaña | Qué prueba | Bueno |
|---|---|---|
| Guía | 8 pasos con sesión de prueba | 200 |
| Sesión | Firma del JWT + whoami | 200 de ficha |
| Puerta | Candado y listados | GET 200 · escritura sin Bearer = 401 |
| Negocio | Mismas URLs que el SPA | GET 200 · POST 400 de negocio (no de campo ausente) |
| Infra | Redis, RQ, S3 | PONG / 4 workers / prefijos |
| Ambiente | Mapa vs devel/prod | Lectura |

El whoami del RUT de prueba trae `oae_id` real (no usar `1` a ciegas). El JWT vive en el campo del navegador, no en la URL ni en el HTML.

En POST/PUT/PATCH el panel deja **editar el JSON** de la fila. Si el API nombra un campo faltante, aparece en `null`; Probar manda `{"json_body": …}`. RNT / Superset / PATCH proceso **no** envían JWT.

- `/_smoke?guia=1` — solo la guía
- `/_smoke?sesion=1` — `GET /usuarios/44444444` con el JWT de prueba
- `POST /_smoke/probe/<id>.json` — un flujo (body opcional `{json_body}`)
- `/_smoke/json` — última corrida (no `/_smoke.json`: el front lo pinta 404)

Respaldo kubectl (el valor no va a git ni a tickets):

```
kubectl -n cpat-cert exec deploy/cpat-smoke -- \
  /opt/pysetup/.venv/bin/python -c "from cpat_api.smoke import mint_access_token; print(mint_access_token('44444444'))"
```

Login real del SPA: ClaveÚnica. `POST /auth/local` es 404 en cert.

Re-correr CLI: `kubectl -n cpat-cert exec deploy/cpat-smoke -- /opt/pysetup/.venv/bin/python -m cpat_api.smoke`

S3: prefijos `cargas/ documentos/ errores/ plantillas/ reports/ transacciones/ versiones/` más canario `_smoke/` (se borra).

---

## Archivos

| | |
|---|---|
| Workflow | `.github/workflows/cpat-api-cert.yaml` |
| Values API / worker / Redis / smoke | `helm/values-cpat-api-cert.yaml`, `values-cpat-api-worker-cert.yaml`, `values-cpat-redis-cert.yaml`, `values-cpat-smoke-cert.yaml` |
| App, auth, worker, contrato | `cpat_api/app.py`, `auth.py`, `worker.py`, `smoke.py` · guía [docs/smoke.md](smoke.md) |
| Imagen | `Dockerfile`, `docker-compose.yml` |

`.env` y `.github/github-env-*.env` no se commitean. Un cambio solo en `docs/` no dispara el pipeline.
