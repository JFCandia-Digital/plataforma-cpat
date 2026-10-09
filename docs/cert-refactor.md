# Cert · CPAT API

Cómo está armado el ambiente cert de este repositorio. Corre en el clúster `eks-cpat-cert-2026`, namespace `cpat-cert`.

Para entrar al código: [guia-del-desarrollador.md](guia-del-desarrollador.md). Atlas del producto (casos de uso y secuencias): [mapa-del-sistema.md](mapa-del-sistema.md).

| | |
|---|---|
| URL | https://cpat.cert.digital.gob.cl |
| Imagen | ECR `cpat-cert-api`, un tag para API y workers |
| Infra (VPC, EKS, RDS, ECR) | repo `infra-ctw-cpat` |
| Secretos | GitHub Environment `cert`. No van a git. |

No hay Envoy, WAF ni CloudFront. TLS y rutas: ALB del Ingress `cpat-cert-external`.

```mermaid
flowchart TB
  U[Usuario] --> ALB[ALB]
  ALB --> Front
  ALB --> API[cpat-api]
```

```mermaid
flowchart TB
  API[cpat-api] --> PG[(Postgres)]
  API --> RD[Redis]
  W[workers RQ] --> RD
  W --> PG
```

---

## Código

Un paquete Flask: `backend`. El negocio está en `modules/`. El login es `modules/autenticacion` (`/oauth`, `/callback/claveunica`, `/refresh`). `auth_local.py` es solo un atajo para el notebook.

| Proceso | Comando |
|---|---|
| API | gunicorn, puerto 8000 (`backend.wsgi`) |
| Worker | `python -m backend.worker` |

`WORKER_MODULE` solo admite `administracion`, `auditoria`, `caracterizacion`, `reporte`. Si la variable existe vacía, el proceso sale: `getenv` no aplica el default.

En el notebook: API en tu máquina + Redis de compose, contra la base y el S3 de cert. Guía: [guia-del-desarrollador.md](guia-del-desarrollador.md).  
`POST /auth/local` responde solo si `ENVIRONMENT` es `local`, `dev` o `devel`. En el cluster es 404.

---

## Login

Mismo flujo que `projects/autenticacion` en devel. ClaveÚnica debe devolver a **esta** URL (registro en ClaveÚnica + `CLAVE_UNICA_REDIRECT_URI`):

`https://cpat.cert.digital.gob.cl/callback/claveunica`

Esa ruta la atiende el **API** (Ingress order 20). El API redirige al SPA:

`https://cpat.cert.digital.gob.cl/auth/callback?token=…&rut=…`

`BASE_URL` en Helm termina en `/`. El front entra con `GET {API_OAUTH}/oauth`.

```mermaid
sequenceDiagram
  autonumber
  actor U as Usuario
  participant SPA as Front
  participant API as API
  participant CU as ClaveUnica

  U->>SPA: Entra
  SPA->>API: GET /oauth
  API-->>U: 302 ClaveUnica  redirect_uri /callback/claveunica
  U->>CU: Autoriza
  CU->>API: GET /callback/claveunica
  Note over API: Ingress order 20
  API->>CU: canje del code
  API-->>SPA: 302 /auth/callback?token=&rut=
```

No hay `POST /auth/login`. El Ingress del API **sí** publica `/callback/claveunica` y `/oauth`. El SPA queda en `/auth/callback`.

---

## Un host, dos Ingress

Mismo `group.name` (`cpat-cert`). Gana el `group.order` más bajo si dos Prefix se pisan.

| | order | paths |
|---|---|---|
| Smoke | 15 | `/_smoke` (informe visual del contrato) |
| API | 20 | `/health`, `/ready`, `/docs`, `/openapi.json`, `/oauth`, `/callback/claveunica`, `/refresh`, `/auth/local`, negocio (`/usuarios`, `/transacciones`, `/auditoria`, `/grupos`, `/carga-masiva`, `/tareas-programadas`, `/integracion`, `/superset`, `/proceso`, `/estado-cumplimiento`, `/envio_notificacion`, …) |
| Front | 100 | `/` (incluye `/auth/callback`) |

No publicar `/auth/callback` en el Ingress del API: esa vuelta es el SPA. `/callback/claveunica` sí va en el API.

IRSA: ServiceAccount `cpat-api` → rol `cpat-cert-api-s3` sobre `bucket-cpat-cert`. Workers y `cpat-smoke` reusan esa SA.

El front no puede ir en order 10 con `/`: tapa `/health` y el callback.

Dentro del pod la API habla HTTP. El ALB termina TLS. `FORCE_HTTPS` va en `false`; si no, Talisman redirige `/health` y el pod no queda Ready.

El workflow hace UPSERT del A-record al hostname del Ingress. Un apply de `7_route53` con el alias del NLB viejo puede pisar ese registro.

---

## Deploy

Push a `cert` que toque `backend/` (incluye `backend/shared/` y `backend/helm/`), `docker/backend/`, `pyproject.toml` o este YAML; o `workflow_dispatch`. Un push solo de docs, scripts o `docker-compose.yml` no corre el job. Runner `ctw-cpat-cert`. Chart: `common-helm-chart` (repo `infra-ctw-github-actions`). Este repo solo aporta values.

```mermaid
flowchart TB
  A[Valida Environment] --> B[Imagen a ECR]
  B --> C[Tokens Helm]
  C --> D[Redis]
  D --> E[API]
  E --> F[DNS al ALB]
  F --> G[Cuatro workers]
  G --> H[cpat-smoke]
  H --> I[contrato in-cluster]
  I --> J[contrato ALB]
```

El job copia el chart de workers **antes** de aplanar el de la API (`install-chart`). Redis y workers se instalan desde esa copia `worker-chart`. Después del flatten esa carpeta ya no sirve para workers (mezcla sondas HTTP de gunicorn con `exec` de RQ; Helm lo rechaza).

### Qué interpola GitHub y qué no

En values, `#{NOMBRE}#` lo llena `replace-tokens` con una Variable del Environment. Si la Variable no existe, el campo queda **vacío** y el job puede seguir.

Van por token: cuenta/región/ECR/cluster, Ingress, `DB_*`, `JWT_SECRET_KEY`, client de ClaveÚnica.

Van escritos en el YAML: callback, URLs de ClaveÚnica, Redis `redis:6379`, buckets `bucket-cpat-cert`, `http://cpat-api:8000`.

Secret del repo (no Variable): `CTW_INFRA_GITHUB_ACTIONS_TOKEN`, para clonar el chart.

Redis: release `redis` en el mismo namespace, `backend/helm/values-cpat-redis-cert.yaml`. Borrarlo tira cache y colas; el próximo job puede recrear el proceso, no los jobs perdidos.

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

Release persistente `cpat-smoke` (misma imagen, `python -m backend.smoke --idle`). El workflow hace `kubectl exec` in-cluster y `--public-only` contra el ALB.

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
  /opt/pysetup/.venv/bin/python -c "from backend.smoke import mint_access_token; print(mint_access_token('44444444'))"
```

Login real del SPA: ClaveÚnica vía `GET /oauth`. `POST /auth/local` es 404 en cert.

Re-correr CLI: `kubectl -n cpat-cert exec deploy/cpat-smoke -- /opt/pysetup/.venv/bin/python -m backend.smoke`

S3: prefijos `cargas/ documentos/ errores/ plantillas/ reports/ transacciones/ versiones/` más canario `_smoke/` (se borra).

---

## Archivos

| | |
|---|---|
| Workflow | `.github/workflows/cpat-api-cert.yaml` |
| Values API / worker / Redis / smoke | `backend/helm/values-cpat-api-cert.yaml`, `values-cpat-api-worker-cert.yaml`, `values-cpat-redis-cert.yaml`, `values-cpat-smoke-cert.yaml` |
| App, auth, worker, contrato | `backend/app.py`, `modules/autenticacion/`, `auth_local.py`, `worker.py`, `smoke.py` · guía [docs/smoke.md](smoke.md) |
| Imagen | `docker/backend/Dockerfile`, `docker-compose.yml` |

`.env` no se commitea. Un cambio solo en `docs/` no dispara el pipeline.
