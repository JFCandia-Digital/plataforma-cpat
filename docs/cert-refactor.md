# Refactor cert · CPAT API

Documenta **qué cambió en la rama `cert`**, **por qué** y **qué no hay que desarmar**.  
Público: quien opere cert, revise un deploy o herede el monolito.

| | |
|---|---|
| Repo | `cpat-ms-backend-api` · rama **`cert`** |
| Ambiente | cuenta CPAT cert · cluster `eks-cpat-cert-2026` · ns **`cpat-cert`** |
| URL | `https://cpat.cert.digital.gob.cl` |
| Infra hermana | `infra-ctw-cpat` (`ctw-cpat-cert/`) — red, EKS, RDS, ECR, runner. **No** crea la app. |
| Commits clave | `21c4d8a` → `696f6ce` |

Secretos (`DB_PASS`, JWT, client ClaveÚnica) viven solo en GitHub Environment `cert`.  
El inventario local `.github/github-env-cpat-api-cert.env` **no se commitea**.

---

## 1. Qué se buscaba

Cert no es una copia de devel/prod con Envoy. Es un **ambiente nuevo, más simple**, para validar el producto detrás de un solo host público.

Tres problemas se atacaron a la vez:

1. **Código**: seis microservicios + `auth-service` implicaban N imágenes, N URLs y N Helm. El front ya hablaba “como si fuera uno”.
2. **Plataforma**: Envoy, WAF y CloudFront no aportaban al go-live de cert y sí sumaban DNS, TLS y fallos opacos.
3. **Deploy**: un chart casero no encajaba con el runner ni con `common-helm-chart` (el mismo patrón de Datos Abiertos).

La línea: **un paquete, una imagen, un host, un namespace, un workflow**.

```mermaid
flowchart LR
  subgraph antes["Antes · devel/prod"]
    F1[Front] --> E[Envoy / NLB]
    E --> A1[auth-service]
    E --> A2[admin]
    E --> A3[otros MS]
    A1 --> R1[(RDS)]
    A2 --> R1
  end

  subgraph despues["Ahora · cert"]
    F2[Front SPA] --> ALB[ALB Ingress]
    ALB --> API[cpat-api monolito]
    ALB --> F2
    API --> RDS[(RDS cert)]
    API --> RD[Redis ns cpat-cert]
    W[4 workers RQ] --> RD
    W --> RDS
  end
```

---

## 2. Decisiones (breve)

| Decisión | Por qué | Qué se evitó |
|---|---|---|
| **Un paquete `cpat_api`** | El front ya apuntaba a un solo host; N repos/imágenes no daban aislamiento real en cert. | Seis charts, seis ECR, URLs cruzadas rotas. |
| **Auth dentro del monolito** (`/auth/*`) | El contrato de `cpat-ms-auth-service` se replica en `cpat_api/auth.py`. Sin sidecar. | Envoy + servicio de auth solo para el login. |
| **Sin Envoy / WAF / CloudFront** | TLS y routing los hace el ALB (`IngressClass cpat-cert-external`). | Capa extra que cert no necesita para el go-live. |
| **Namespace fijo `cpat-cert`** | No reutilizar `cpat` (leftovers devel). Redis y API juntos. | Workers que no resuelven `redis` o pisan otro env. |
| **`common-helm-chart`** | Misma acción `install-chart` que el resto del ecosistema. Este repo solo aporta **values**. | Chart casero que diverge en cada fix. |
| **Tokens `#{VAR}#` solo para secretos/IDs AWS** | Lo estable (URL, S3, Redis, ClaveÚnica pública) va **en duro** en Helm. | Values vacíos porque faltó una Variable de GH. |
| **Placeholders `__WORKER_*__` por `sed`** | `replace-tokens` **vacía** un `#{TOKEN}#` si no existe la Variable. `WORKER_MODULE` vacío tumba el proceso. | CrashLoop `WORKER_MODULE inválido:`. |
| **Workers con `worker-chart` (copia)** | `install-chart` aplana el chart y le pone los values del API (probes HTTP). | Helm: *may not specify more than 1 handler type*. |
| **Callback único `/auth/callback`** | Front, authorize y `redirect_uri` del token **deben ser el mismo string**. | `invalid_grant` / 404 de gunicorn en la vuelta de ClaveÚnica. |
| **`FORCE_HTTPS=false` detrás del ALB** | Gunicorn no termina TLS. Talisman redirigía `/health` → el pod nunca Ready. | Rollout eterno / atomic uninstall. |
| **UPSERT DNS en cada deploy** | El ALB del Ingress puede cambiar. Terraform de `7_route53` aún piensa en NLB legado. | Host público apuntando a un balancer muerto. |

---

## 3. Código: de `projects/` a un monolito

`21c4d8a` — *un proyecto `cpat_api`; se quitan los microservicios en `projects/`*.

Antes cada dominio era un proyecto Poetry (imagen + entrypoint). Ahora:

```
cpat_api/
  app.py          create_app — blueprints + /health /ready
  auth.py         /auth/login /refresh /verify /local
  wsgi.py         gunicorn
  worker.py       RQ: WORKER_MODULE ∈ {administracion, auditoria, caracterizacion, reporte}
  modules/        negocio (rutas que el front ya conocía)
  workers/        consumidores RQ
libs/             jwt, claveunica, db, …
```

Misma imagen Docker (`python:3.13` + Poetry). El API arranca con gunicorn; el worker con:

```text
python -m cpat_api.worker
```

`WORKER_MODULE` **tiene** que ser uno de los cuatro nombres. Si la variable existe vacía, el default de `getenv` **no aplica** — por eso el placeholder no puede quedar en blanco.

```mermaid
flowchart TB
  IMG["Imagen cpat-cert-api:SHORT_SHA"]
  IMG --> API["Deployment cpat-api<br/>gunicorn :8000"]
  IMG --> W1["worker-administracion<br/>cola administracion_process"]
  IMG --> W2["worker-auditoria<br/>cola auditoria"]
  IMG --> W3["worker-caracterizacion<br/>cola rnt_integracion"]
  IMG --> W4["worker-reporte<br/>cola reportes"]

  API --> PG[(RDS Postgres)]
  API --> REDIS[(Redis :6379)]
  W1 --> REDIS
  W2 --> REDIS
  W3 --> REDIS
  W4 --> REDIS
  W1 --> PG
  W2 --> PG
  W3 --> PG
  W4 --> PG
```

**Mejora:** un tag ECR alimenta API y colas. No hay “el worker quedó en la imagen vieja”.  
**Costo aceptado:** un bug de runtime del monolito afecta todos los módulos; se mitiga con réplicas (API ×2) y workers separados (un crash de reportes no tumba gunicorn).

Local (`a470542`): Compose levanta Postgres + Redis + API (`8010`). Workers con `--profile workers`. `/auth/local` emite JWT **solo** si `ENVIRONMENT` es `local|dev|devel`.

---

## 4. Auth y ClaveÚnica

El SPA inicia authorize contra ClaveÚnica con `redirect_uri = LOGIN_URI` del front:

`https://cpat.cert.digital.gob.cl/auth/callback`

Esa URL es **página Vue**, no un endpoint Flask. El callback hace POST `{code,state}` a `/auth/login`. El API intercambia el code con **exactamente** el mismo `redirect_uri` (`REDIRECT_URL` / `CLAVE_UNICA_REDIRECT_URI`).

```mermaid
sequenceDiagram
  actor U as Usuario
  participant SPA as Front SPA
  participant ALB as ALB
  participant CU as ClaveÚnica
  participant API as cpat-api

  U->>SPA: Entrar
  SPA->>CU: /openid/authorize<br/>redirect_uri = .../auth/callback
  CU->>U: Login
  CU->>ALB: GET /auth/callback?code&state
  Note over ALB: group.order front = 100<br/>API no publica /auth Prefix
  ALB->>SPA: index.html
  SPA->>ALB: POST /auth/login
  ALB->>API: /auth/login
  API->>CU: token (mismo redirect_uri, sin quote extra)
  CU-->>API: access_token
  API-->>SPA: {token, rut}
```

### Por qué se partió `/auth`

El ALB, en un mismo `group.name`, gana el **`group.order` más bajo**. El front tiene `order: 100` y path `/`. El API tiene `order: 20`.

Si el API publicaba **`/auth` Prefix**, `GET /auth/callback` iba a gunicorn → **404**. El usuario volvía de ClaveÚnica a una API, no al SPA.

Quedaron solo rutas reales del monolito:

- `/auth/login` · `/auth/refresh` · `/auth/verify` · `/auth/local`

`/auth/callback` lo sirve nginx del front.

### `redirect_uri` sin `urllib.parse.quote`

ClaveÚnica compara el string **tal cual**. Encodear de nuevo el URI ya registrado produce `invalid_grant`. `dbdae6e` lo dejó plano.

La URI legacy `/callback/claveunica` (módulo `autenticacion`) **no** se usa en el flujo SPA de cert.

---

## 5. Tráfico público: un host, dos Ingress

```mermaid
flowchart TB
  DNS["cpat.cert.digital.gob.cl<br/>A-alias Route53"] --> ALB["ALB internet-facing<br/>grupo cpat-cert · ACM"]

  ALB -->|"order 20 · paths de API"| API["Service cpat-api:8000"]
  ALB -->|"order 100 · /"| FRONT["Service frontend:80 → 8080"]

  API --> GUNI[gunicorn]
  FRONT --> NGX[nginx SPA]
```

Reglas que importan:

- **Más específico gana por path**; si dos Prefix pisan, gana el `group.order` menor.
- `/` del front **no** puede ir en order 10: se come `/health` y el callback.
- Probes del API son HTTP **dentro** del pod (`/health`, `/ready`). El ALB termina TLS; gunicorn habla HTTP. Por eso `FORCE_HTTPS=false` (`6cbd37e`).

Cada deploy del workflow hace **UPSERT** del A-alias al hostname del Ingress (`93c98f9`). No se aplica `7_route53` a ciegas: el state de Terraform todavía describe el NLB de Envoy.

---

## 6. Pipeline cert

Workflow: `.github/workflows/cpat-api-cert.yaml`  
Runner: `ctw-cpat-cert` · Environment GH: `cert`.

```mermaid
flowchart TD
  P[push a cert] --> V[Validar Variables GH]
  V --> B[build-and-push-to-ecr]
  B --> T["replace-tokens #{VAR}#"]
  T --> L[Rechazar tokens huérfanos]
  L --> C[Checkout common-helm-chart]
  C --> CP[Copiar worker-chart]
  CP --> R[helm upgrade redis]
  R --> I["install-chart · release cpat-api<br/>aplana el chart"]
  I --> D[UPSERT Route53 → ALB]
  D --> U[Unlock workers pending-*]
  U --> W["4 × helm upgrade worker-chart<br/>sed de nombre / módulo / cola"]
```

### Qué interpola GH y qué no

| En Variables `cert` | En duro en Helm |
|---|---|
| Cuenta, región, ECR, cluster | `ENVIRONMENT`, timezone, `LOG_CONFIG` |
| IngressClass, scheme, group, host, ACM | URLs ClaveÚnica públicas |
| `DB_*` | Redis `redis:6379` |
| `JWT_SECRET_KEY` | Buckets S3 `bucket-cpat-cert` |
| `CLAVE_UNICA_CLIENT_ID` / `SECRET` | `REDIRECT*` = `…/auth/callback` |
| | URLs internas `http://cpat-api:8000` |

Secret de **repo** (no Variable): `CTW_INFRA_GITHUB_ACTIONS_TOKEN` — clona `infra-ctw-github-actions`.

### Redis

Release Helm `redis` en **el mismo ns**. El workflow lo instala **antes** del API, desde `common-helm-chart` + `values-cpat-redis-cert.yaml` (no se aplana). No destruir el Redis a mano “para probar”.

---

## 7. Workers: la parte que más se rompió (y por qué)

Objetivo: cuatro releases (`cpat-api-worker-{modulo}`), misma imagen, `args: python -m cpat_api.worker`.

Tres fallos reales, todos por **reusar el chart del API** o **el interpolador de GH**:

```mermaid
flowchart LR
  subgraph bug1["1 · replace-tokens"]
    A1["#{WORKER_MODULE}# sin Variable"] --> B1["value vacío"]
    B1 --> C1["CrashLoop<br/>módulo inválido"]
  end

  subgraph bug2["2 · install-chart aplana"]
    A2["values.yaml del API<br/>httpGet /health"] --> B2["+ exec true del worker"]
    B2 --> C2["Helm: más de un handler"]
  end

  subgraph bug3["3 · grep del comentario"]
    A3["comentario __WORKER_*__"] --> B3["grep __WORKER_"]
    B3 --> C3["Job rojo · API ya deployed"]
  end
```

| Fix | Qué hace |
|---|---|
| `413553c` | Placeholders `__WORKER_NAME__` / `__WORKER_MODULE__` / `__QUEUE_NAME__`. El loop hace `sed`. `replace-tokens` no los toca. |
| `b5dce31` | Copia `common-helm-chart` → `worker-chart` **antes** de aplanar. Workers se instalan como Redis: chart limpio + values propios. |
| `258d8ce` | Probes del worker son `exec: true` (proceso RQ, no HTTP). |
| `696f6ce` | La validación mira **claves YAML**, no comentarios. Unlock de releases `pending-*` (borrar el pod no sirve: el Deployment lo recrea). |

```mermaid
flowchart TB
  CH[common-helm-chart] --> COPY[cp → worker-chart]
  CH --> FLAT["install-chart aplana<br/>+ values del API<br/>release cpat-api"]
  COPY --> WA[cpat-api-worker-administracion]
  COPY --> WB[cpat-api-worker-auditoria]
  COPY --> WC[cpat-api-worker-caracterizacion]
  COPY --> WR[cpat-api-worker-reporte]
```

Borrar un pod en CrashLoop **no** arregla nada. Hay que: (1) corregir ConfigMap/values, o (2) `helm uninstall` / unlock del secret `sh.helm.release.v1…` si quedó `pending-install`. El workflow ya intenta (2) antes del loop.

---

## 8. Qué mejoró, en la práctica

```mermaid
flowchart LR
  subgraph old["Mundo MS + Envoy"]
    O1["~6 imágenes app"]
    O2["N charts / N URLs"]
    O3["Envoy + WAF + CF"]
    O4["auth-service aparte"]
  end
  subgraph now["Cert"]
    N1["1 imagen"]
    N2["API + Redis + 4 workers"]
    N3["1 ALB / 1 host"]
    N4["/auth en el monolito"]
  end
  old --> now
```

Bajan imágenes y proxies. Las releases Helm de ahora son **un propósito cada una** (API, cola, Redis), no seis APIs distintas.

Mejoras concretas:

- **Un contrato HTTP** para el front (`API_BASE` = mismo host que la web).
- **Login predecible**: una URI registrada en ClaveÚnica, un path de Ingress, un POST `/auth/login`.
- **Deploy repetible**: push a `cert` construye, instala Redis si falta, API, DNS, workers.
- **Menos Variables GH**: menos “el pipeline pasó y el pod arrancó vacío”.
- **Falla aislada de colas**: un worker no comparte probes HTTP con gunicorn.
- **Local alineado**: Compose usa la misma idea (una imagen, `WORKER_MODULE`).

---

## 9. Mapa de commits (`cert`)

| Commit | Qué |
|---|---|
| `21c4d8a` | Monolito: se va `projects/`, nace `cpat_api`. |
| `a470542` | Local: LOG_CONFIG, Compose, `/auth/local`. |
| `6fe35ae` | Primer workflow + chart casero. |
| `6e70a42` | Values + `common-helm-chart`; se tira el chart propio. |
| `4fd6f22` | YAML del job de workers válido. |
| `a7a037d` | ns `cpat-cert` + Redis en el workflow. |
| `93c98f9` | UPSERT DNS al ALB. |
| `6cbd37e` | `FORCE_HTTPS=false`. |
| `dbdae6e` | Callback SPA + `redirect_uri` sin quote. |
| `258d8ce` | Probes worker `exec`. |
| `413553c` | Placeholders `__WORKER_*__`. |
| `b5dce31` | `worker-chart` aislado. |
| `696f6ce` | Validación de values (no comentarios) + unlock Helm. |

---

## 10. Operación: no desarmar

- **No** aplicar `7_waf` / `7_cloudfront` / Envoy.  
- **No** aplicar `7_route53` con el alias viejo al NLB: pisa el UPSERT del workflow.  
- **No** destruir Redis ni el ns `cpat-cert`.  
- **No** volver a poner path Ingress `/auth` (Prefix) en el API.  
- **No** usar `#{WORKER_MODULE}#`: `replace-tokens` lo deja vacío.  
- **No** instalar workers desde el chart **después** de `install-chart` (ya está aplanado).  
- **No** commitear `.env` ni `github-env-*.env`.  
- Borrar un pod worker no desinstala el release. Usar Helm.

Re-deploy: push a `cert` (paths del workflow) o `workflow_dispatch`.

---

## 11. Archivos de record

| Pieza | Path |
|---|---|
| Workflow | `.github/workflows/cpat-api-cert.yaml` |
| Values API | `helm/values-cpat-api-cert.yaml` |
| Values worker | `helm/values-cpat-api-worker-cert.yaml` |
| Values Redis | `helm/values-cpat-redis-cert.yaml` |
| Factory | `cpat_api/app.py` |
| Auth | `cpat_api/auth.py` |
| Worker entry | `cpat_api/worker.py` |
| Imagen | `Dockerfile` · `docker-compose.yml` |

IaC (otro repo): `infra-ctw-cpat/ctw-cpat-cert/README.md` — orden de layers. Este documento cubre **solo la app**.
