# Cert · CPAT API

Cómo está armado el ambiente cert de este repositorio. Corre en el clúster `eks-cpat-cert-2026`, namespace `cpat-cert`.

Atlas del producto (casos de uso y secuencias): [mapa-del-sistema.md](mapa-del-sistema.md).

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

En el notebook el compose lee el `.env` de cada persona.  
`POST /auth/local` responde solo si `ENVIRONMENT` es `local`, `dev` o `devel`. En el cluster es 404.

---

## Login

Mismo flujo que `projects/autenticacion` en devel. ClaveÚnica debe devolver a **esta** URL (registro en ClaveÚnica + `CLAVE_UNICA_REDIRECT_URI`):

`https://cpat.cert.digital.gob.cl/callback/claveunica`

Esa ruta la atiende el **API** (Ingress order 20). El API redirige al SPA:

`https://cpat.cert.digital.gob.cl/auth/callback?token=…&rut=…`

`BASE_URL` en Helm termina en `/`. El front entra con `GET /oauth` (mismo host).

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
| API | 20 | `/health`, `/ready`, `/oauth`, `/callback/claveunica`, `/refresh`, `/auth/local`, negocio (`/usuarios`, `/transacciones`, `/auditoria`, `/grupos`, `/carga-masiva`, `/tareas-programadas`, `/integracion`, `/superset`, `/proceso`, `/estado-cumplimiento`, …) |
| Front | 100 | `/` (incluye `/auth/callback`) |

No publicar `/auth/callback` en el Ingress del API: esa vuelta es el SPA. `/callback/claveunica` sí va en el API.

IRSA: ServiceAccount `cpat-api` → rol `cpat-cert-api-s3` sobre `bucket-cpat-cert`. Los workers reusan esa SA.

El front no puede ir en order 10 con `/`: tapa `/health` y el callback.

Dentro del pod la API habla HTTP. El ALB termina TLS. `FORCE_HTTPS` va en `false`; si no, Talisman redirige `/health` y el pod no queda Ready.

El workflow hace UPSERT del A-record al hostname del Ingress. Un apply de `7_route53` con el alias del NLB viejo puede pisar ese registro.

---

## Deploy

Push a `cert` que toque `backend/` (incluye `backend/shared/`), `infra/helm/` del API, `docker/backend/`, `pyproject.toml` o este YAML; o `workflow_dispatch`. Un push solo de docs, scripts o `docker-compose.yml` no corre el job. Runner `ctw-cpat-cert`. Chart: `common-helm-chart` (repo `infra-ctw-github-actions`). Este repo solo aporta values.

```mermaid
flowchart TB
  A[Valida Environment] --> B[Imagen a ECR]
  B --> C[Tokens Helm]
  C --> D[Redis]
  D --> E[API]
  E --> F[DNS al ALB]
  F --> G[Cuatro workers]
```

El job copia el chart de workers **antes** de aplanar el de la API (`install-chart`). Redis y workers se instalan desde esa copia `worker-chart`. Después del flatten esa carpeta ya no sirve para workers (mezcla sondas HTTP de gunicorn con `exec` de RQ; Helm lo rechaza).

### Qué interpola GitHub y qué no

En values, `#{NOMBRE}#` lo llena `replace-tokens` con una Variable del Environment. Si la Variable no existe, el campo queda **vacío** y el job puede seguir.

Van por token: cuenta/región/ECR/cluster, Ingress, `DB_*`, `JWT_SECRET_KEY`, client de ClaveÚnica.

Van escritos en el YAML: callback, URLs de ClaveÚnica, Redis `redis:6379`, buckets `bucket-cpat-cert`, `http://cpat-api:8000`.

Secret del repo (no Variable): `CTW_INFRA_GITHUB_ACTIONS_TOKEN`, para clonar el chart.

Redis: release `redis` en el mismo namespace, `infra/helm/values-cpat-redis-cert.yaml`. Borrarlo tira cache y colas; el próximo job puede recrear el proceso, no los jobs perdidos.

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

Login real del SPA: ClaveÚnica vía `GET /oauth`. `POST /auth/local` es 404 en cert.

S3: prefijos `cargas/ documentos/ errores/ plantillas/ reports/ transacciones/ versiones/`.

---

## Archivos

| | |
|---|---|
| Workflow | `.github/workflows/cpat-api-cert.yaml` |
| Values API / worker / Redis / front | `infra/helm/values-cpat-api-cert.yaml`, `values-cpat-api-worker-cert.yaml`, `values-cpat-redis-cert.yaml`, `values-cpat-front-cert.yaml` |
| App, auth, worker | `backend/app.py`, `modules/autenticacion/`, `auth_local.py`, `worker.py` |
| Imagen | `backend/Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml` |

`.env` no se commitea. Un cambio solo en `docs/` no dispara el pipeline.
