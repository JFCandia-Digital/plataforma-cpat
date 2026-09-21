# Mapa del sistema · CPAT cert

1. [Contexto](#1-contexto-dónde-corre-cada-pieza)
2. [Actores](#2-actores)
3. [Casos de uso](#3-casos-de-uso)
4. [Secuencias](#4-secuencias)
5. [Flujos](#5-flujos-de-decisión)
6. [Módulos](#6-mapa-de-módulos--prefix-http)
7. [Datos](#7-datos-un-bucket-un-schema-un-pool)
8. [Índice de código](#8-cómo-leer-el-código-mañana)
9. [Fichas de caso](#9-fichas-de-caso-para-revisar)
10. [Más secuencias](#10-más-secuencias)
11. [Estados](#11-estados)
12. [Sesión en el SPA](#12-sesión-en-el-spa)

Este documento es el atlas del producto en el repositorio `cpat-ms-backend-api`, rama `cert`: actores, casos de uso, secuencias y estados. Si recién llegas, empieza por la [guía del desarrollador](guia-del-desarrollador.md). El cluster está en [cert-refactor.md](cert-refactor.md). El notebook, en [local-env.md](local-env.md).

**Producto:** CPAT (caracterización de procedimientos administrativos del Estado). El funcionario entra con ClaveÚnica, elige su institución —en el código, OAE: organismo de la administración del Estado— y un perfil, y desde ahí trabaja periodos, fichas, cargas, documentos y reportes.

**Este proceso:** un Flask (`backend/app.py`) en el host `cpat.cert.digital.gob.cl`, sin proxy Envoy. El mismo negocio, cuando se trabajaba como microservicios, vivía en carpetas `projects/`.

Las rutas están en `backend/modules/*/routes/*.py`. El balanceador las publica según `helm/values-cpat-api-cert.yaml` (el API tiene prioridad 20).

---

## 1. Contexto (dónde corre cada pieza)

El funcionario entra por HTTPS. El ALB reparte según el path. El notebook no pasa por el ALB: VPN + SSO al API, Redis de compose (`:6380`).

```mermaid
flowchart TB
  F[Funcionario] --> ALB[ALB cpat-cert]
  CU[ClaveUnica] --> ALB
  ALB --> SPA[Front  orden 100]
  ALB --> API[API :8000  orden 20]
  ALB --> SM[Smoke /_smoke  orden 15]
```

```mermaid
flowchart TB
  API[cpat-api] --> RDS[(Postgres schema cpat)]
  API --> S3[(S3 bucket-cpat-cert)]
  API --> RD[(Redis)]
```

```mermaid
flowchart TB
  IMG[Misma imagen Docker]
  IMG --> API[gunicorn :8000]
  IMG --> W[python -m backend.worker]
  W --> A[administracion]
  W --> B[auditoria]
  W --> C[caracterizacion]
  W --> D[reporte]
```

| Pieza | Qué es | Qué no es |
|---|---|---|
| `cpat-api` | Un proceso, todos los blueprints | Seis Flask detrás de Envoy |
| `cpat-front` | Otro repo. Ruta de menú reportes: `/reportes` | No vive en `/reports` (eso es el API) |
| Ingress API order 20 | `/callback/claveunica`, negocio, `/docs` | No publica `/auth/callback` (eso es el SPA) |
| Ingress front order 100 | `/` y `/auth/callback` | No debe ir en order 10 con `/` (tapa `/health`) |
| RDS / S3 | Cuenta cert | Aurora devel ni buckets devel |
| Redis | Cache de listados + colas RQ | No cachear `/estado-periodo` |
| Workers | `python -m backend.worker` + `WORKER_MODULE` | No hay worker de autenticacion ni de transaccion |

---

## 2. Actores

Los perfiles viven en `cpat.perfiles` / políticas (`check_permission`). No inventar gates: si el SPA o el API niegan, primero mirar **qué mide** la política.

| Actor | Quién | Qué hace en este sistema |
|---|---|---|
| Visitante | Sin JWT | Solo llega a `/oauth` o (laptop) `POST /auth/local` |
| Funcionario autenticado | JWT 4 h, identity = RUT | Opera con OAE + perfil en headers/query |
| Administrador (perfil 1) | Catálogo y periodos | Instituciones, usuarios, grupos, ventanas, cargas masivas |
| Invitado general (perfil 6) | Lectura amplia | No se rige por `period.teamCount` |
| Encargado institucional / IM (perfil 7) | Institución propia | Filtros PA, caracterización de su OAE |
| CTD (perfil 2) | Equipo de caracterización | Arma el equipo; `teamCount` cuenta perfiles 3/4/8 |
| Editor (perfil 4) | Cargas y fichas | Transacciones; no pide `/transacciones/filtro` |
| Operador laptop | `ENVIRONMENT=local\|dev\|devel` | Mismo API, RDS/S3 remotes, Redis compose |
| Pipeline / smoke | `cpat-smoke` | Contrato en `/_smoke`, no es negocio |

---

## 3. Casos de uso

Cada bloque es un actor. Los recuadros son los casos que el código atiende hoy. El detalle de ruta y archivo está en la tabla.

```mermaid
flowchart TB
  V[Visitante] --> UC0[Iniciar sesion ClaveUnica]
  V --> UC0c[Ver Swagger /docs]
```

```mermaid
flowchart TB
  Dev[Dev laptop] --> UC0b[Atajo auth/local]
```

```mermaid
flowchart TB
  A[Administrador] --> UC1[ABM instituciones]
  A --> UC2[ABM usuarios y grupos]
  A --> UC3[Abrir o cerrar periodo]
  A --> UC5[Carga masiva Excel]
  A --> UC6[Tareas programadas]
```

```mermaid
flowchart TB
  F[Funcionario] --> UC4[Ver estado-periodo]
  F --> UC7[Caracterizar PA / formulario]
  F --> UC9[Subir y validar transacciones]
  F --> UC10[Publicar y previsualizar documentos]
  F --> UC11[Pedir reporte y bajar job]
  F --> UC12[Consultar auditoria]
  F --> UC13[Ayuda FAQ / manuales]
```

```mermaid
flowchart TB
  CTD[CTD / Editor] --> UC7b[Caracterizar PA / formulario]
  CTD --> UC8[Integrar tramites / Superset]
  CTD --> UC9b[Subir y validar transacciones]
```

```mermaid
flowchart TB
  IG[Invitado general] --> UC4b[Ver estado-periodo]
  IG --> UC7c[Caracterizar PA / formulario]
```

### Contrato por caso (ruta + archivo)

| ID | Caso | Ruta principal | Código |
|---|---|---|---|
| UC0 | Login ClaveÚnica | `GET /oauth` → `GET /callback/claveunica` → SPA `/auth/callback?token=&rut=` | `backend/modules/autenticacion/routes/autenticacion.py` |
| UC0b | Login laptop | `POST /auth/local` (404 en cluster) | `backend/auth_local.py` |
| UC0c | Swagger | `GET /docs`, spec `GET /openapi.json` | `backend/swagger_policy.py` |
| UC1 | Instituciones | `GET/POST /instituciones`, `GET/PUT /instituciones/<oae_id>` | `administracion/routes/administracion.py` |
| UC2 | Usuarios / grupos / perfiles | `/usuarios`, `/grupos`, `/perfiles` | idem |
| UC3 | Periodos | `GET/POST /periodos`, `PUT/DELETE /periodos/<id>` | idem + `utils/period_overlap.py` |
| UC4 | Estado de ventana | `GET /estado-periodo` | **sin cache Redis** |
| UC5 | Carga masiva | `/carga-masiva/...` + S3 `cargas/` | idem |
| UC6 | Cron | `/tareas-programadas/tareas` | worker `administracion` |
| UC7 | Caracterización | `/caracterizacion/<oae>`, formulario pregunta/respuesta | `caracterizacion/routes/caracterizacion.py` |
| UC8 | Integración | `/integracion/tramites`, `/superset` | worker `caracterizacion` |
| UC9 | Transacciones | `/transacciones/uploadurl`, `validacion`, `datos`, `archivo` | `transaccion/routes/transaccion.py` |
| UC10 | Documentos | `/contenidos/documentos`, `/contenidos/archivo/<id>` | `contenido/routes/contenido.py` |
| UC11 | Reportes | enqueue + `GET /reports/jobs/<id>` | `reporte/routes/reporte.py` + worker `reporte` |
| UC12 | Auditoría | `/auditoria/registros`, `/detalle` | `auditoria/routes/auditoria.py` |
| UC13 | Ayuda | `/ayuda/preguntas_frecuentes`, `/ayuda/manuales` | contenido |

Refresh de JWT: `POST /refresh` (pide **refresh** token). El redirect de login **no** manda `refresh_token` al SPA; por eso el access en cert dura **4 horas**.

---

## 4. Secuencias

### 4.1 Login ClaveÚnica (el único login de negocio)

`CLAVE_UNICA_REDIRECT_URI` es del **API** (`…/callback/claveunica`). `BASE_URL` termina en `/`.

```mermaid
sequenceDiagram
  autonumber
  actor U as Usuario
  participant SPA as Front
  participant API as API autenticacion
  participant CU as ClaveUnica

  U->>SPA: Entra / login
  SPA->>API: GET /oauth
  API->>API: state en Redis 1800s
  API-->>U: 302 a ClaveUnica
  U->>CU: Autoriza
  CU->>API: GET /callback/claveunica
  Note over API: Ingress order 20
  alt state vencido
    API-->>U: 400 Expired State
  else RUT inactivo
    API-->>SPA: 302 auth/error
  else ok
    API->>CU: canje + userinfo
    API->>API: busca RUT en Postgres
    API-->>SPA: 302 auth/callback?token=&rut=
    Note over SPA: Sin refresh_token. JWT cert 4h.
  end
```

### 4.2 Atajo de laptop (no reemplaza /oauth)

```mermaid
sequenceDiagram
  autonumber
  actor Dev as Dev
  participant API as cpat-api
  participant RDS as Postgres

  Dev->>API: POST /auth/local {rut}
  alt ENVIRONMENT no es local/dev/devel
    API-->>Dev: 404 disabled
  else rut vacio
    API-->>Dev: 400
  else
    API->>RDS: SELECT rut FROM cpat.usuarios WHERE estado
    alt no hay fila
      API-->>Dev: 404
    else
      API-->>Dev: 200 {token, rut}
    end
  end
```

### 4.3 Pedido de negocio (JWT + permiso + pool)

Casi todos los GET de tablas pasan por `list_cache` (Redis TTL ~180 s) excepto `/estado-periodo`.

```mermaid
sequenceDiagram
  autonumber
  actor U as Funcionario
  participant SPA as Front
  participant API as API
  participant RDS as Postgres

  U->>SPA: Accion de pantalla
  SPA->>API: HTTP + Bearer + oae/perfil
  alt sin JWT
    API-->>SPA: 401 Missing Authorization Header
  else sin permiso
    API-->>SPA: 403
  else listado en cache Redis
    API-->>SPA: 200 JSON
  else
    API->>RDS: SQL schema cpat  pool 1-8
    opt escritura
      API->>API: bust Redis + auditoria
    end
    API-->>SPA: 200 o 4xx de negocio
  end
```

### 4.4 Abrir un periodo (solape = regla, no bug)

`POST /periodos` no excluye un id. `PUT` sí excluye el propio `period_id`.

```mermaid
sequenceDiagram
  autonumber
  actor A as Administrador
  participant SPA as Front
  participant API as POST /periodos
  participant RDS as Postgres

  A->>SPA: Guardar ventana
  SPA->>API: body fechas
  alt solape period_overlap
    API-->>SPA: 403 {fechas: Las fechas se solapan}
    Note over SPA: Mostrar el JSON. No relajar la regla.
  else
    API->>RDS: INSERT periodo
    API-->>SPA: 2xx
  end
```

### 4.5 Transacción: presign → S3 → validar

```mermaid
sequenceDiagram
  autonumber
  actor E as Editor
  participant SPA as Front
  participant API as transaccion
  participant S3 as bucket-cpat-cert
  participant RDS as Postgres

  E->>SPA: Elegir archivo
  SPA->>API: GET /transacciones/uploadurl
  API-->>SPA: URL firmada prefijo transacciones/cargas/{oae}/
  SPA->>S3: PUT objeto
  SPA->>API: GET /transacciones/validacion
  API->>S3: lee / valida
  alt periodo cerrado
    API-->>SPA: fuera de periodo
  else sin create_transactions
    API-->>SPA: No cuenta con los permisos
  else
    API->>RDS: persiste
    API-->>SPA: GET /transacciones/datos
  end
```

El editor **no** llama `GET /transacciones/filtro` (combo de instituciones).

### 4.6 Documento: alta + preview same-origin

Cert **presigna y streaema** con `S3_BUCKET_NAME=bucket-cpat-cert`, no con el host que venga en `document_location` de un dump.

```mermaid
sequenceDiagram
  autonumber
  actor U as Funcionario
  participant SPA as Front vue-pdf
  participant API as contenido
  participant S3 as bucket-cpat-cert documentos/

  U->>SPA: Subir / ver ficha
  SPA->>API: GET /contenidos/upload_file_url
  API-->>SPA: presign
  SPA->>S3: PUT documentos/{uuid}.pdf
  SPA->>API: POST /contenidos/documentos
  Note over SPA: Listado trae url_preview=/contenidos/archivo/id
  U->>SPA: Abrir PDF
  SPA->>API: GET /contenidos/archivo/id
  API->>S3: GetObject bucket cert
  API-->>SPA: stream same-origin
  Note over SPA: Pasar Uint8Array a vue-pdf. No blob: ni URL del bucket.
```

### 4.7 Reporte asíncrono (RQ)

El menú del SPA es `/reportes`. El axios pega a `API_REPORTES + /reports`.

El worker corre en paralelo. Primero el pedido; después lo que escribe el worker.

```mermaid
sequenceDiagram
  autonumber
  actor U as Funcionario
  participant SPA as Front /reportes
  participant API as reporte

  U->>SPA: Pedir consolidado / archivo
  SPA->>API: POST que encola
  API-->>SPA: job_id
  loop poll
    SPA->>API: GET /reports/jobs/{id}
    alt finished
      API-->>SPA: URL re-firmada region del bucket
    else failed
      API-->>SPA: error sin traceback crudo
    else
      API-->>SPA: queued / started
    end
  end
```

```mermaid
sequenceDiagram
  autonumber
  participant W as worker reporte
  participant Q as Redis cola RQ
  participant RDS as Postgres
  participant S3 as reports/

  W->>Q: dequeue
  W->>RDS: cursor servidor + xlsxwriter
  W->>S3: PUT reports/
```

Timeout CT 3600 s. Worker reporte va a 4Gi. Filtro de municipalidades: el SQL espera `Municipios` / `Municipalidad`.

### 4.8 Swagger en cert (Talisman + CDN)

Camino que funciona. Si ves JSON 404, la imagen es vieja (`OPENAPI /docs-spec`). Si ves el HTML del front, el Ingress mandó `/docs` al Nuxt. Bookmark viejo: `GET /docs-spec/docs` → 302 `/docs`.

```mermaid
sequenceDiagram
  autonumber
  actor Dev as Persona
  participant Nav as Navegador
  participant API as GET /docs
  participant CDN as cdn.jsdelivr.net

  Dev->>Nav: abre /docs
  Nav->>API: GET /docs
  API-->>Nav: HTML SwaggerUI + CSP jsdelivr
  Nav->>CDN: swagger-ui js/css
  Nav->>API: GET /openapi.json
```

---

## 5. Flujos de decisión

### 5.1 ¿Quién atiende la URL?

```mermaid
flowchart TB
  R[Request a cpat.cert.digital.gob.cl]
  R --> P{path}
  P -->|/_smoke| S[cpat-smoke orden 15]
  P -->|/oauth /callback /docs /usuarios /reports| A[cpat-api orden 20]
  P -->|/auth/callback y el resto| F[cpat-front orden 100]
```

`/reports` como página del Nuxt no existe: el API responde JSON `items`. El menú es `/reportes`.

### 5.2 ¿Login o 404?

En el cluster:

```mermaid
flowchart TB
  L[Quiere sesion] --> O[GET /oauth]
  O --> CU[ClaveUnica]
  CU --> CB[GET /callback/claveunica]
  CB --> U{usuario activo?}
  U -->|no| E[/auth/error]
  U -->|si| T[/auth/callback?token&rut]
```

En el laptop (`ENVIRONMENT=local|dev|devel`), si ClaveÚnica no tiene localhost:

```mermaid
flowchart TB
  L[Quiere sesion] --> AL[POST /auth/local]
  AL --> U2{rut activo?}
  U2 -->|no| E[404]
  U2 -->|si| JSON[token + rut]
```

### 5.3 Arranque laptop vs cluster

Cluster:

```mermaid
flowchart TB
  start[Quiero el API] --> helm[Push cert con backend/libs/helm]
```

Laptop:

```mermaid
flowchart TB
  start[Quiero el API] --> vpn{VPN 10.77.40.0/24 + SSO ctw_cpat_cert?}
  vpn -->|no| stop[Parar: los datos son RDS/S3 cert]
  vpn -->|si| env[Copiar .env.example a .env]
  env --> reach{El contenedor llega al RDS?}
  reach -->|si| dc[docker compose up --build -d]
  reach -->|no| host[compose cpat-redis + scripts/dev_up.py]
  dc --> docs[http://127.0.0.1:8000/docs]
  host --> docs
```

### 5.4 Deploy (mismo orden que cert-refactor)

```mermaid
flowchart TB
  A[Valida Environment GitHub cert] --> B[Build imagen ECR cpat-cert-api]
  B --> C[Tokens Helm]
  C --> D[Redis]
  D --> E[API]
  E --> F[DNS A al ALB]
  F --> G[4 workers]
  G --> H[cpat-smoke]
```

`FORCE_HTTPS=false` dentro del pod: el ALB termina TLS. Si Talisman fuerza HTTPS al `/health`, el pod no queda Ready.

---

## 6. Mapa de módulos → prefix HTTP

Todos se registran en `backend/app.py`. Autenticación usa `PREFIX` (vacío en cert).

```mermaid
flowchart TB
  APP[create_app]
  APP --> AUTH[autenticacion  /oauth /callback /refresh]
  APP --> LOC[auth_local  /auth/local]
  APP --> SW[swagger  /docs]
```

```mermaid
flowchart TB
  APP[create_app]
  APP --> ADM[administracion  /instituciones /usuarios /periodos]
  APP --> CAR[caracterizacion  /caracterizacion /integracion /superset]
  APP --> TRX[transaccion  /transacciones]
  APP --> CON[contenido  /contenidos /ayuda]
  APP --> AUD[auditoria  /auditoria]
  APP --> REP[reporte  /reports]
  APP --> MIG[migracion]
```

---

## 7. Datos: un bucket, un schema, un pool

Un bucket. Cada módulo usa un prefijo:

```mermaid
flowchart TB
  S3[bucket-cpat-cert]
  S3 --> D[documentos/  contenido]
  S3 --> T[transacciones/cargas/oae/  transaccion]
  S3 --> P[plantillas/  administracion]
  S3 --> C[cargas/usuarios y caracterizacion/]
  S3 --> R[reports/  reporte + worker]
  S3 --> V[versiones/]
```

```mermaid
flowchart TB
  Pool[ThreadedConnectionPool] --> SCH[(Postgres search_path=cpat)]
```

En un solo gunicorn el pool evita un TCP a RDS por cada `with`.

Variables de bucket (`S3_BUCKET_NAME`, `S3_UPLOAD_BUCKET`, `S3_REPORTS_BUCKET`) apuntan al **mismo** nombre. El código de cada módulo sigue leyendo la suya.

`DB_PORT` es el de Postgres. Nunca el `PORT` de gunicorn.

---

## 8. Cómo leer el código mañana

Orden de entrada: [guia-del-desarrollador.md](guia-del-desarrollador.md).

| Pregunta | Dónde |
|---|---|
| ¿Dónde está el login? | `backend/modules/autenticacion/routes/autenticacion.py` |
| ¿Por qué 4 h de JWT? | El redirect no manda `refresh_token`; `backend/app.py` |
| ¿Por qué hay pool en el conector? | `libs/db-connector/.../connector.py` |
| ¿Por qué Swagger en blanco? | `backend/swagger_policy.py` |
| ¿Qué libs quedaron? | `CHANGELOG.md` + `tests/test_libs_alignment.py` |
| ¿Qué paths pisa el ALB? | `helm/values-cpat-api-cert.yaml` |
| ¿El front pega bien? | `cpat-front`: `API_OAUTH` + `/oauth`, menú `/reportes` |

---

## 9. Fichas de caso (para revisar)

Cada ficha: actor, disparo, éxito, fallos que **el código ya tiene**. No son deseos.

### UC0 · Iniciar sesión con ClaveÚnica

| | |
|---|---|
| Actor | Visitante |
| Disparo | SPA `GET {API_OAUTH}/oauth` |
| Éxito | 302 a `{BASE_URL}auth/callback?token=&rut=` · usuario activo en `cpat.usuarios` |
| Fallos | state vencido → 400 · RUT ausente/inactivo → `/auth/error` · canje CU falla → 500 |
| No está | `POST /auth/login` · `refresh_token` en el redirect |
| Código | `autenticacion/routes/autenticacion.py` |

### UC0b · Atajo laptop

| | |
|---|---|
| Actor | Dev con `ENVIRONMENT=local\|dev\|devel` |
| Disparo | `POST /auth/local` `{rut}` |
| Éxito | `{token, rut}` |
| Fallos | cluster cert → 404 · rut vacío → 400 · inactivo → 404 |
| Código | `backend/auth_local.py` |

### UC3 · Abrir o editar periodo

| | |
|---|---|
| Actor | Administrador |
| Disparo | `POST /periodos` o `PUT /periodos/<id>` |
| Éxito | 2xx, `bust_tables('periodos')` |
| Fallo de negocio | 403 `{fechas:[…solapan…]}` · `period_overlap.overlap_forbidden_message` |
| Detalle | POST no excluye id. PUT excluye el propio. `?current_cpat_period=` es auditoría, no el id a excluir. |
| Código | `administracion/routes` + `utils/period_overlap.py` |

### UC4 · ¿Hay ventana abierta?

| | |
|---|---|
| Actor | Cualquier JWT |
| Disparo | `GET /estado-periodo?…` + headers rut/oae/perfil |
| Éxito | JSON de ventana actual |
| Fallos | args inválidos → 400 · sin JWT → 401 · `oae_id` undefined → 400 schema |
| Prohibido | Cache Redis · llamarlo desde `/auth/profile` (el layout aún no eligió OAE) |
| Código | `administracion.py` `period_status` |

### UC7 · Formulario de un PA

| | |
|---|---|
| Actor | Funcionario / CTD / editor con OAE |
| Disparo | `GET …/formulario/pregunta/<cod_pa>` luego `GET …/formulario/respuesta/<pa_id>` luego `PUT` respuestas |
| Éxito | Preguntas 200 lista o `[]` · respuestas **siempre 200 []** si no hay filas (nunca 404 vacío) |
| Fallos | PUT audita `caracterizacion/registro` · Integrity → 4xx de negocio |
| Admin | query `oae_id_admin` para ver otra OAE |
| Código | `caracterizacion/routes` + `bussines/formulario.py` + `utils/respuesta_rows.py` |

### UC7b · Filtro PA (combo instituciones)

| | |
|---|---|
| Actor | Solo perfiles 1, 6, 7 (Admin / IG / IM) |
| Disparo | `GET /caracterizacion/filtro-pa` |
| Éxito | 200 `[{key,value}]` o 204 sin OAEs |
| Front | No llamar este GET con editor/CTD/AI. Un 403 no se “arregla” inventando política. |
| Código | `list_pas_filter` → `get_pas_filter` |

### UC9 · Carga de transacciones

| | |
|---|---|
| Actor | Editor / quien tenga `create_transactions` |
| Disparo | `uploadurl` → PUT S3 → `validacion` → `datos` |
| Fallos | Periodo cerrado → “Fuera de periodo” · sin permiso → “No cuenta con los permisos…” (no es `upload_file: inactivo`) |
| Front | No pedir `/transacciones/filtro` |
| Código | `transaccion/routes/transaccion.py` |

### UC11 · Job de reporte

| | |
|---|---|
| Actor | Quien tenga `view_reports` (el gate de página **no** es `view_records`) |
| Disparo | Encolar + poll `GET /reports/jobs/<id>` |
| Éxito | `finished` + URL re-firmada (región del **bucket**) |
| Fallo | `failed` + `error` corto · job inexistente → `error: No se encontró el trabajo` |
| Front | Menú `/reportes`, axios `/reports` |
| Código | `reporte/routes/reporte.py` + `workers/reporte.py` |

---

## 10. Más secuencias

### 10.1 Formulario PA (respuestas vacías = 200)

Si esto vuelve 404, el SPA no pide `/pregunta` y el menú queda en 0%.

```mermaid
sequenceDiagram
  autonumber
  actor U as Funcionario
  participant SPA as Front ficha PA
  participant API as caracterizacion
  participant RDS as Postgres

  U->>SPA: Abre PA
  SPA->>API: GET formulario/pregunta/cod
  API->>RDS: preguntas cache Redis o SQL
  Note over API: sin filas = 200 []
  API-->>SPA: 200 preguntas o []
  SPA->>API: GET formulario/respuesta/pa_id
  Note over API: pa_id invalido o 0 filas = 200 []
  API-->>SPA: 200 array
  U->>SPA: Guardar
  SPA->>API: PUT respuesta + rut oae perfil
  API->>RDS: upsert
  API->>API: bust Redis + auditoria
  API-->>SPA: 2xx
```

### 10.2 Carga masiva de usuarios

```mermaid
sequenceDiagram
  autonumber
  actor A as Administrador
  participant SPA as Front
  participant API as administracion
  participant S3 as cargas/usuarios
  participant RDS as Postgres

  A->>SPA: Bajar plantilla
  SPA->>API: GET /carga-masiva/plantillas/usuarios
  API->>S3: objeto plantilla
  API-->>SPA: archivo
  A->>SPA: Subir Excel
  SPA->>API: POST /carga-masiva/usuarios
  API->>S3: PUT cargas/usuarios
  API->>RDS: valida e inserta
  alt filas malas
    API-->>SPA: 4xx de negocio
  else
    API-->>SPA: 2xx
    SPA->>API: GET /carga-masiva/carga-archivo/usuarios
  end
```

Caracterización masiva: mismas rutas con `…/caracterizacion` y prefijo `cargas/caracterizacion/`.

### 10.3 Integración RNT (job, no sync)

```mermaid
sequenceDiagram
  autonumber
  actor A as Admin o CTD
  participant SPA as Front
  participant API as POST /integracion/tramites

  A->>SPA: Cargar tramites RNT
  SPA->>API: POST /integracion/tramites
  API-->>SPA: 202 {task_id}
  SPA->>API: GET .../id/status
  opt cancelar
    SPA->>API: DELETE .../id
  end
```

```mermaid
sequenceDiagram
  autonumber
  participant W as worker caracterizacion
  participant Q as Redis RQ

  W->>Q: dequeue load_rnt_data
  W-->>Q: result
```

Superset: `POST /superset` + `GET /superset/<tarea_id>/status`, mismo patrón de cola.

### 10.4 Auditoría (lectura)

Las escrituras de negocio ya dejaron fila vía `@audit.web_audit`. Este módulo solo lee.

```mermaid
sequenceDiagram
  autonumber
  actor A as Quien ve auditoria
  participant SPA as Front
  participant API as auditoria
  participant RDS as tablas auditoria

  A->>SPA: Filtros seccion / fechas
  SPA->>API: GET /auditoria/filtros/seccion
  API-->>SPA: secciones
  SPA->>API: GET /auditoria/registros + headers + qs
  alt fechas invalidas
    API-->>SPA: 400
  else
    API->>RDS: read_audit_register
    API-->>SPA: pagina
  end
  SPA->>API: GET /auditoria/registros/detalle?registro_id
  API-->>SPA: detalle
```

### 10.5 Notificación de contenido

```mermaid
sequenceDiagram
  autonumber
  actor A as Admin contenidos
  participant SPA as Front
  participant API as contenido
  participant RDS as plantillas
  participant Mail as notificador externo

  A->>SPA: ABM plantilla
  SPA->>API: POST/PUT /contenidos/notificaciones
  API->>RDS: guarda
  A->>SPA: Enviar
  SPA->>API: POST /contenidos/enviar_notificacion
  API->>Mail: NOTIFICADOR_SRV_URL
  API-->>SPA: 2xx
```

Automáticas: `/contenidos/notificaciones_automaticas` + `/contenidos/auto_notification`. Apertura/cierre de periodo también programa tareas (`/tareas-programadas`) vía worker administración.

---

## 11. Estados

### 11.1 Job RQ (reportes / RNT / Superset)

```mermaid
stateDiagram-v2
  [*] --> queued: enqueue
  queued --> started: worker toma
  started --> finished: S3 o result
  started --> failed: excepcion
  queued --> canceled: DELETE task
  finished --> [*]
  failed --> [*]
  canceled --> [*]
```

Poll: `GET /reports/jobs/<id>` o `…/status`. `finished` en reportes **re-firma** la URL (región del bucket, no `AWS_REGION` a ciegas).

### 11.2 Periodo

```mermaid
stateDiagram-v2
  [*] --> Borrador: POST sin solape
  Borrador --> Abierto: fecha_inicio
  Abierto --> Cerrado: fecha_fin o cierre
  Borrador --> Rechazado: POST/PUT con solape 403
  Rechazado --> Borrador: otras fechas
  Cerrado --> [*]
```

“Fuera de periodo” en transacciones es este estado, no un permiso `upload_file`.

### 11.3 PA / procedimiento

```mermaid
stateDiagram-v2
  [*] --> Pendiente: alta caracterizacion
  Pendiente --> Borrado: DELETE
  Borrado --> Pendiente: PUT change_pa_status
```

---

## 12. Sesión en el SPA

El API no “elige perfil”. El front manda `rut`, `oae`, `perfil` en headers (`SecurityHeaders`). Sin OAE numérico no hay que pegarle a `/estado-periodo`.

```mermaid
flowchart TB
  T[JWT en sessionStorage] --> P{Hay oae_id numerico y perfil?}
  P -->|no| Home[Home / selector institucion]
  P -->|si| EP[GET /estado-periodo]
  EP --> Menu[Menu segun politicas]
```

```mermaid
flowchart TB
  G{usePolicie / teamCount}
  G -->|perfil 1 o 6| Ok[Entra: no rige teamCount]
  G -->|CTD 2 sin equipo 3/4/8| Deny[access-denied cierra sesion]
```

El editor (4) no llama `GET /transacciones/filtro`. `GET /caracterizacion/filtro-pa` solo perfiles 1, 6 y 7.

`/auth/access-denied` **cierra la sesión**. Un 403 de negocio (solape, NotAdmin, periodo) debe mostrarse en la pantalla, no mandar a access-denied.

---

Fin del mapa. Cluster: [cert-refactor.md](cert-refactor.md). Laptop: [local-env.md](local-env.md).
