# Mapa del sistema · CPAT cert

Para entender **este repo** (`cpat-ms-backend-api`, rama `cert`) y revisarlo con el equipo.
Los deltas justificados (por qué cert no es un copy-paste de devel) están en [devel-es-la-ley.md](devel-es-la-ley.md). El cluster: [cert-refactor.md](cert-refactor.md). Laptop: [local-env.md](local-env.md).

**Producto:** CPAT (caracterización de procedimientos administrativos del Estado). El funcionario entra por ClaveÚnica, elige institución (OAE) y perfil, y opera ventanas de periodo, fichas, cargas, documentos y reportes.

**Este proceso:** un Flask (`backend/app.py`), un host `cpat.cert.digital.gob.cl`, sin Envoy. En devel el mismo negocio vive en varios microservicios bajo `projects/`.

Fuente de las rutas: `backend/modules/*/routes/*.py` y `helm/values-cpat-api-cert.yaml` (Ingress order 20).

---

## 1. Contexto (dónde corre cada pieza)

```mermaid
flowchart TB
  subgraph usuarios [Personas]
    F[Funcionario con ClaveUnica]
    Dev[Dev en laptop]
  end

  subgraph borde [Un host HTTPS]
    ALB[ALB Ingress group cpat-cert]
    SPA[cpat-front Nuxt]
    API[cpat-api Gunicorn :8000]
    SM[cpat-smoke /_smoke]
  end

  subgraph datos [Datos de cert - no son devel]
    RDS[(RDS Postgres schema cpat)]
    S3[(S3 bucket-cpat-cert + prefijos)]
    RD[(Redis ns cpat)]
  end

  subgraph async [Misma imagen, otro comando]
    W1[worker administracion]
    W2[worker auditoria]
    W3[worker caracterizacion]
    W4[worker reporte]
  end

  CU[ClaveUnica]

  F --> ALB
  Dev -->|VPN + SSO| API
  Dev -->|compose :6380| RD
  ALB -->|order 100 /| SPA
  ALB -->|order 20 /oauth /usuarios /docs ...| API
  ALB -->|order 15 /_smoke| SM
  SPA -->|API_OAUTH + API_BASE| API
  F --> CU
  CU -->|GET /callback/claveunica| ALB
  API --> RDS
  API --> S3
  API --> RD
  W1 --> RD
  W2 --> RD
  W3 --> RD
  W4 --> RD
  W1 --> RDS
  W2 --> RDS
  W3 --> RDS
  W4 --> RDS
  W4 --> S3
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

Cada óvalo es un caso que el código atiende hoy. La flecha es “el actor lo dispara”.

```mermaid
flowchart LR
  subgraph fuera [Fuera de sesion]
    UC0((Iniciar sesion ClaveUnica))
    UC0b((Atajo laptop auth/local))
    UC0c((Ver Swagger /docs))
  end

  subgraph admin [Administracion]
    UC1((ABM instituciones))
    UC2((ABM usuarios y grupos))
    UC3((Abrir o cerrar periodo))
    UC4((Ver estado-periodo))
    UC5((Carga masiva Excel))
    UC6((Tareas programadas))
  end

  subgraph negocio [Negocio del periodo]
    UC7((Caracterizar PA / formulario))
    UC8((Integrar tramites / Superset))
    UC9((Subir y validar transacciones))
    UC10((Publicar y previsualizar documentos))
    UC11((Pedir reporte y bajar job))
    UC12((Consultar auditoria))
    UC13((Ayuda FAQ / manuales))
  end

  V[Visitante] --> UC0
  V --> UC0c
  Dev[Dev laptop] --> UC0b
  A[Administrador] --> UC1
  A --> UC2
  A --> UC3
  A --> UC5
  A --> UC6
  F[Funcionario] --> UC4
  F --> UC7
  F --> UC9
  F --> UC10
  F --> UC11
  F --> UC12
  F --> UC13
  CTD[CTD / Editor] --> UC7
  CTD --> UC8
  CTD --> UC9
  IG[Invitado general] --> UC4
  IG --> UC7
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

Refresh de JWT: `POST /refresh` (pide **refresh** token). El redirect de login **no** manda `refresh_token` al SPA; por eso el access en cert dura **4 horas**. Ver devel-es-la-ley § JWT.

---

## 4. Secuencias

### 4.1 Login ClaveÚnica (el único login de negocio)

`CLAVE_UNICA_REDIRECT_URI` es del **API** (`…/callback/claveunica`). `BASE_URL` termina en `/`.

```mermaid
sequenceDiagram
  actor U as Usuario
  participant SPA as cpat-front
  participant ALB as ALB
  participant API as cpat-api autenticacion
  participant Redis as Redis cache state
  participant CU as ClaveUnica
  participant RDS as Postgres usuarios

  U->>SPA: Entra / login
  SPA->>ALB: GET {API_OAUTH}/oauth
  ALB->>API: GET /oauth
  API->>API: generate_state
  API->>Redis: SET state 1800s
  API-->>U: 302 a ClaveUnica authorize
  U->>CU: Autoriza
  CU->>ALB: GET /callback/claveunica?code&state
  Note over ALB: Ingress API order 20
  ALB->>API: Flask autenticacion
  API->>Redis: GET state
  alt state vencido
    API-->>U: 400 Expired State
  end
  API->>CU: canje code por access_token CU
  API->>CU: userinfo RolUnico.numero
  API->>RDS: UsuariosRepositorio.verificar_usuario
  alt RUT no existe o inactivo
    API-->>SPA: 302 {BASE_URL}auth/error
  else ok
    API->>API: create_access_token identity=rut
    API-->>SPA: 302 {BASE_URL}auth/callback?token=&rut=
    Note over SPA: No llega refresh_token. JWT cert 4h.
  end
```

### 4.2 Atajo de laptop (no reemplaza /oauth)

```mermaid
sequenceDiagram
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
  actor U as Funcionario
  participant SPA as Front
  participant API as Blueprint
  participant JWT as flask-jwt-extended
  participant ACL as check_permission
  participant Cache as Redis list_cache
  participant Pool as DbConnector pool
  participant RDS as Postgres
  participant Aud as auditoria_service

  U->>SPA: Accion de pantalla
  SPA->>API: HTTP + Bearer + oae/perfil
  API->>JWT: identity = RUT
  alt sin header
    API-->>SPA: 401 Missing Authorization Header
  end
  API->>ACL: politica del endpoint
  alt no autorizado
    API-->>SPA: 403
  end
  opt listado cacheable
    API->>Cache: GET list:tabla:oae:perfil:qs
    alt hit
      API-->>SPA: 200 JSON
    end
  end
  API->>Pool: getconn DB_POOL_MIN/MAX
  Pool->>RDS: SQL schema cpat
  opt escritura
    API->>Cache: bust_tables
    API->>Aud: @audit.web_audit
  end
  API-->>SPA: 200/4xx de negocio
```

### 4.4 Abrir un periodo (solape = regla, no bug)

`POST /periodos` no excluye un id. `PUT` sí excluye el propio `period_id`.

```mermaid
sequenceDiagram
  actor A as Administrador
  participant SPA as Front
  participant API as POST /periodos
  participant Val as period_overlap
  participant RDS as Postgres

  A->>SPA: Guardar ventana
  SPA->>API: body fechas
  API->>Val: hay otra ventana que se pisa?
  alt solape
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

```mermaid
sequenceDiagram
  actor U as Funcionario
  participant SPA as Front /reportes
  participant API as reporte
  participant Q as Redis cola RQ
  participant W as worker reporte
  participant RDS as Postgres
  participant S3 as reports/

  U->>SPA: Pedir consolidado / archivo
  SPA->>API: POST que encola
  API->>Q: job
  API-->>SPA: job_id
  loop poll
    SPA->>API: GET /reports/jobs/{id}
    API->>Q: fetch_job
    alt finished
      API->>S3: resign_s3_get_url region del bucket
      API-->>SPA: status finished + URL
    else failed
      API-->>SPA: error sin traceback crudo
    else
      API-->>SPA: queued / started
    end
  end
  W->>Q: dequeue
  W->>RDS: cursor servidor + xlsxwriter
  W->>S3: PUT reports/
```

Timeout CT 3600 s. Worker reporte va a 4Gi. Filtro de municipalidades: el SQL espera `Municipios` / `Municipalidad`.

### 4.8 Swagger en cert (Talisman + CDN)

```mermaid
sequenceDiagram
  actor Dev as Persona
  participant Nav as Navegador
  participant API as GET /docs
  participant CDN as cdn.jsdelivr.net

  Dev->>Nav: abre /docs
  Nav->>API: GET /docs
  alt imagen vieja OPENAPI /docs-spec
    API-->>Nav: JSON 404
  else Ingress manda al Nuxt
    API-->>Nav: HTML del front
  else ok
    API-->>Nav: HTML SwaggerUI + CSP con jsdelivr
    Nav->>CDN: swagger-ui js/css
    Nav->>API: GET /openapi.json
    opt bookmark viejo
      Dev->>API: GET /docs-spec/docs
      API-->>Nav: 302 /docs
    end
  end
```

---

## 5. Flujos de decisión

### 5.1 ¿Quién atiende la URL?

```mermaid
flowchart TD
  R[Request a cpat.cert.digital.gob.cl]
  R --> P{path}
  P -->|/_smoke| S[cpat-smoke order 15]
  P -->|/oauth /callback/claveunica /docs /usuarios /reports ...| A[cpat-api order 20]
  P -->|/auth/callback y el resto SPA| F[cpat-front order 100]
  P -->|/reports como pagina Nuxt| X[ERROR: el API devuelve JSON items]
  X --> Y[Usar menu /reportes]
```

### 5.2 ¿Login o 404?

```mermaid
flowchart TD
  L[Quiere sesion]
  L --> C{cluster ENVIRONMENT=cert?}
  C -->|si| O[GET /oauth]
  C -->|laptop local/dev/devel| Q{ClaveUnica tiene localhost?}
  Q -->|si| O
  Q -->|no| AL[POST /auth/local]
  O --> CU[ClaveUnica]
  CU --> CB[GET /callback/claveunica]
  CB --> U{usuario en cpat.usuarios activo?}
  U -->|no| E[/auth/error]
  U -->|si| T[/auth/callback?token&rut]
  AL --> U2{rut activo?}
  U2 -->|no| 404
  U2 -->|si| JSON[token + rut]
```

### 5.3 Arranque laptop vs cluster

```mermaid
flowchart TD
  start[Quiero el API]
  start --> where{Donde}
  where -->|cluster| helm[Push rama cert - workflow cpat-api-cert]
  where -->|laptop| vpn{VPN 10.77.40.0/24 + SSO ctw_cpat_cert?}
  vpn -->|no| stop[Parar: los datos son RDS/S3 cert]
  vpn -->|si| env[Copiar .env.example a .env - no commitear]
  env --> reach{El contenedor llega al RDS?}
  reach -->|si| dc[docker compose up --build -d]
  reach -->|no| host[docker compose up -d cpat-redis + python3 scripts/dev_up.py]
  dc --> docs[http://127.0.0.1:8000/docs]
  host --> docs
```

### 5.4 Deploy (mismo orden que cert-refactor)

```mermaid
flowchart TD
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
flowchart LR
  APP[create_app]
  APP --> ADM[administracion /instituciones /usuarios /periodos ...]
  APP --> CAR[caracterizacion /caracterizacion /integracion /superset]
  APP --> TRX[transaccion /transacciones]
  APP --> CON[contenido /contenidos /ayuda]
  APP --> AUD[auditoria /auditoria]
  APP --> REP[reporte /reports]
  APP --> MIG[migracion]
  APP --> AUTH[autenticacion /oauth /callback/claveunica /refresh]
  APP --> LOC[auth_local /auth/local]
  APP --> SW[swagger /docs]
```

---

## 7. Datos: un bucket, un schema, un pool

```mermaid
flowchart TB
  subgraph s3 [bucket-cpat-cert]
    D[documentos/]
    T[transacciones/cargas/oae/]
    P[plantillas/]
    C[cargas/usuarios y caracterizacion/]
    R[reports/]
    V[versiones/]
  end

  CON[contenido] --> D
  TRX[transaccion] --> T
  ADM[administracion] --> P
  ADM --> C
  REP[reporte + worker] --> R

  subgraph pg [RDS]
    SCH[search_path=cpat]
  end

  Pool[ThreadedConnectionPool] --> SCH
  Note1[Devel abre un TCP por with]
  Note1 -.-> Pool
```

Variables de bucket (`S3_BUCKET_NAME`, `S3_UPLOAD_BUCKET`, `S3_REPORTS_BUCKET`) apuntan al **mismo** nombre. El código de cada módulo sigue leyendo la suya.

`DB_PORT` es el de Postgres. Nunca el `PORT` de gunicorn.

---

## 8. Cómo leer el código mañana

| Pregunta | Dónde |
|---|---|
| ¿El login es el de ellos? | `backend/modules/autenticacion/routes/autenticacion.py` vs devel `projects/autenticacion` |
| ¿Por qué 4 h de JWT? | [devel-es-la-ley.md](devel-es-la-ley.md) |
| ¿Por qué el pool no es el de devel? | `libs/db-connector/.../connector.py` + § 10 |
| ¿Por qué Swagger en blanco? | `backend/swagger_policy.py` |
| ¿Qué libs quedaron? | `CHANGELOG.md` + `tests/test_libs_alignment.py` |
| ¿Qué paths pisa el ALB? | `helm/values-cpat-api-cert.yaml` |
| ¿El front pega bien? | `cpat-front`: `API_OAUTH` + `/oauth`, menú `/reportes` |

Si el negocio se siente distinto a devel y **no** está en devel-es-la-ley, es bug o pedido nuevo: no “otra arquitectura”.
