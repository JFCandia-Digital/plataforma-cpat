# Cómo quedó cert (y por qué)

Esta guía es para quien abre la rama `cert` y necesita **entender el ajuste sin adivinar**.  
No es un ADR frío: explica el cambio como se lo contarías a un compañero que entra al repo hoy.

Al final de cada sección hay un recuadro **Si te toca cambiar esto** — ahí está lo práctico.

---

## En una frase

Antes CPAT era **varios microservicios detrás de Envoy**.  
En cert es **una sola API Flask**, un **solo host público**, y **cuatro workers** que usan la **misma imagen**. El login de ClaveÚnica termina en el **front**, no en gunicorn.

---

## Dónde estás parado

| Pregunta | Respuesta |
|---|---|
| ¿Qué repo? | Este: `cpat-ms-backend-api` |
| ¿Qué rama? | **`cert`** |
| ¿Dónde corre? | Cluster `eks-cpat-cert-2026`, namespace **`cpat-cert`** |
| ¿URL? | [https://cpat.cert.digital.gob.cl](https://cpat.cert.digital.gob.cl) |
| ¿Quién crea servidores, RDS, ECR? | Otro repo: `infra-ctw-cpat`. **Este repo solo despliega la app** (Helm + workflow). |
| ¿Dónde están las contraseñas? | GitHub → Environment **`cert`**. Nunca en git. El archivo local `.github/github-env-cpat-api-cert.env` es tu cheat-sheet: **no lo subas**. |

Si vienes de devel/prod, no copies Envoy, WAF ni CloudFront. Cert se diseñó **más simple a propósito**.

---

## 1. El problema que veníamos arrastrando

Tres cosas se pisaban entre sí:

1. **El código** vivía en varios proyectos (`projects/…`). Cada uno era una imagen, un Helm y una URL. El front, en la práctica, ya hablaba con “un solo backend”.
2. **La plataforma** (Envoy + WAF + CloudFront) agregaba DNS y TLS de más. Para cert no aportaban y sí oscurecían los errores.
3. **El deploy** usaba un chart inventado acá. El resto del ecosistema (Datos, etc.) ya usa `common-helm-chart`. Íbamos a pelear contra la herramienta en cada pipeline.

La apuesta de cert:

> **Un paquete, una imagen Docker, un host, un namespace, un workflow.**

```mermaid
flowchart LR
  subgraph antes["Cómo se pensaba antes"]
    F1[Front] --> E[Envoy]
    E --> A1[auth-service]
    E --> A2[admin]
    E --> A3[otros servicios]
    A1 --> R1[(Base de datos)]
    A2 --> R1
  end

  subgraph despues["Cómo es cert hoy"]
    F2[Front] --> ALB[Balanceador ALB]
    ALB --> API[Una sola API]
    ALB --> F2
    API --> RDS[(Postgres cert)]
    API --> RD[Redis]
    W[4 workers de colas] --> RD
    W --> RDS
  end
```

---

## 2. Decisiones, en cristiano

Lee esta tabla si solo tienes 2 minutos.

| Qué decidimos | En simple | Si lo revertimos, pasa esto |
|---|---|---|
| Todo el negocio en el paquete `cpat_api` | Un Flask, varios módulos adentro. El front pega a un solo host. | Otra vez N imágenes y URLs que se desincronizan. |
| Login en la misma API (`/auth/login`, etc.) | Ya no hay un microservicio solo para auth. | Volver a Envoy + `auth-service` solo para el callback. |
| Sin Envoy, WAF ni CloudFront | El ALB de Kubernetes termina HTTPS y reparte rutas. | Capas que cert no necesita y que ya nos rompieron el DNS. |
| Namespace `cpat-cert` (no `cpat`) | Casa limpia. Redis y API se ven entre ellos por el nombre `redis`. | Workers que no encuentran Redis o pisan restos de otro ambiente. |
| Helm del ecosistema (`common-helm-chart`) | Este repo **solo escribe values**. El chart lo trae el pipeline. | Un chart “nuestro” que nadie más mantiene. |
| En Helm, secreto sí / URL no | Lo que cambia por cuenta AWS o password va `#{ASI}#`. Lo estable (callback, S3, Redis) va **escrito**. | Un token sin Variable en GitHub → el pod arranca con el campo **vacío**. |
| Workers con `__NOMBRE__` y `sed` | Esos huecos **no** los llena GitHub. Los llena el loop del workflow. | `WORKER_MODULE` vacío → el worker muere al toque. |
| Chart aparte para workers | El paso que instala la API **aplana** el chart y le pone probes HTTP. Los workers no pueden usar esa carpeta. | Helm se niega: “más de un tipo de probe”. |
| Callback `…/auth/callback` | Es una **página del front**. Las tres puntas (front, ClaveÚnica, API) deben decir **el mismo texto**. | Login que vuelve a un 404 o `invalid_grant`. |
| `FORCE_HTTPS=false` en el pod | El ALB ya pone HTTPS. Adentro el proceso habla HTTP. | El probe `/health` se redirige a HTTPS, el pod nunca queda Ready. |
| El pipeline actualiza el DNS | Cada deploy deja el dominio apuntando al ALB **de ahora**. | El usuario abre una URL que apunta a un balanceador viejo. |

---

## 3. El código: de muchos proyectos a uno

Antes cada dominio (admin, reportes, …) era su propio Poetry.  
Ahora todo vive acá:

```
cpat_api/
  app.py       ← arranca Flask y registra los módulos
  auth.py      ← login / refresh / verify / login local
  wsgi.py      ← lo que usa gunicorn en el cluster
  worker.py    ← entra a la cola que diga WORKER_MODULE
  modules/     ← el negocio (mismas rutas que ya conocía el front)
  workers/     ← procesos que consumen Redis
libs/          ← jwt, claveunica, db, …
```

**Una imagen** (`Dockerfile`, Python 3.13). Cambia el *comando*:

| Rol | Cómo arranca |
|---|---|
| API | `gunicorn … cpat_api.wsgi:application` (puerto 8000) |
| Worker | `python -m cpat_api.worker` |

El worker lee `WORKER_MODULE`. Solo acepta:

`administracion` · `auditoria` · `caracterizacion` · `reporte`

Ojo: si la variable **existe pero está vacía**, Python **no** usa el default. Por eso nunca debe quedar en blanco en el ConfigMap.

```mermaid
flowchart TB
  IMG["Misma imagen ECR"]
  IMG --> API["API · gunicorn :8000"]
  IMG --> W1["Worker administración<br/>cola administracion_process"]
  IMG --> W2["Worker auditoría<br/>cola auditoria"]
  IMG --> W3["Worker caracterización<br/>cola rnt_integracion"]
  IMG --> W4["Worker reportes<br/>cola reportes"]

  API --> PG[(Postgres)]
  API --> REDIS[(Redis)]
  W1 --> REDIS
  W2 --> REDIS
  W3 --> REDIS
  W4 --> REDIS
  W1 --> PG
  W2 --> PG
  W3 --> PG
  W4 --> PG
```

**Lo bueno:** API y colas salen del mismo tag. No existe “el worker se quedó en la imagen de ayer”.  
**El precio:** un bug grave en el proceso HTTP pega a todos los módulos. Por eso hay **2 réplicas** de API y **un Deployment por cola** (si se cae reportes, gunicorn sigue).

### En tu máquina

```bash
cp .env.example .env
docker compose up          # API en localhost:8010
docker compose --profile workers up   # las 4 colas
```

`/auth/local` (login sin ClaveÚnica) **solo** responde si `ENVIRONMENT` es `local`, `dev` o `devel`. En cert da 404. Así no se escapa un bypass a internet.

> **Si te toca cambiar esto**  
> - Código de negocio → `cpat_api/modules/<modulo>/`  
> - Login ClaveÚnica → `cpat_api/auth.py`  
> - Nueva cola → agrega el nombre en `worker.py` (lista `allowed`), un servicio en `docker-compose.yml` y una fila en el loop del workflow.

---

## 4. Login con ClaveÚnica (el flujo que hay que respetar)

Imagina tres papeles que tienen que decir **la misma dirección**:

1. El **front**, cuando manda al usuario a ClaveÚnica (`LOGIN_URI`).
2. **ClaveÚnica**, cuando lo devuelve.
3. El **API**, cuando canjea el `code` por token (`REDIRECT_URL` / `CLAVE_UNICA_REDIRECT_URI`).

Esa dirección en cert es:

`https://cpat.cert.digital.gob.cl/auth/callback`

Eso **no es Flask**. Es una ruta Vue. El navegador carga el SPA, y el SPA hace `POST /auth/login` con `{ code, state }`.

```mermaid
sequenceDiagram
  actor U as Usuario
  participant SPA as Front
  participant ALB as Balanceador
  participant CU as ClaveÚnica
  participant API as API

  U->>SPA: Quiere entrar
  SPA->>CU: “después devuélvelo a /auth/callback”
  CU->>U: Pide clave
  CU->>ALB: GET /auth/callback?code=…
  Note over ALB: Esa ruta la atiende el front,<br/>no la API
  ALB->>SPA: La página Vue
  SPA->>API: POST /auth/login
  API->>CU: Cambio el code (misma URL, sin recodificar)
  CU-->>API: token
  API-->>SPA: token + rut
```

### Por qué el Ingress de la API no lleva `/auth` completo

El ALB junta front y API en el mismo grupo. Si dos rutas se pisan, gana la de **número más bajo**.

- API: orden `20` (pasa primero).
- Front: orden `100` y path `/` (el “todo lo demás”).

Si la API publicaba `/auth` (todo lo que empiece así), **también se comía** `/auth/callback`. El usuario volvía de ClaveÚnica y gunicorn respondía **404**.

Por eso la API solo expone lo que realmente implementa:

- `/auth/login`
- `/auth/refresh`
- `/auth/verify`
- `/auth/local` (inútil en cert, no molesta)

`/auth/callback` se lo queda nginx del front.

### No recodificar la URL

ClaveÚnica compara el `redirect_uri` **letra por letra**. Si el API le manda la URL “encodeada” otra vez, responde `invalid_grant`. En `auth.py` va **tal cual**, sin `urllib.parse.quote`.

La ruta vieja `/callback/claveunica` (módulo `autenticacion`) **no** es el login del SPA. No la uses en cert.

> **Si te toca cambiar esto**  
> Cambia **las tres puntas** juntas: values del front (`LOGIN_URI`), values del API (`REDIRECT*` / `CLAVE_UNICA_REDIRECT_URI`) y lo registrado en ClaveÚnica. Si una queda distinta, el login se rompe aunque el código esté bien.

---

## 5. Un dominio, dos Ingress

```mermaid
flowchart TB
  DNS["cpat.cert.digital.gob.cl"] --> ALB["ALB con certificado"]

  ALB -->|"rutas de API · orden 20"| API["cpat-api :8000"]
  ALB -->|"todo lo demás / · orden 100"| FRONT["front nginx :8080"]
```

Reglas fáciles de recordar:

- El front **no** puede tener orden `10` con path `/`: se come `/health` y el callback.
- Adentro del pod el API habla **HTTP**. El candado HTTPS lo pone el ALB. Por eso `FORCE_HTTPS=false`.
- Cada deploy del workflow **reescribe el DNS** para que el dominio siga al ALB actual. No corras a ciegas el Terraform de `7_route53`: todavía describe el balanceador viejo de Envoy y te puede pisar el registro.

> **Si te toca cambiar esto**  
> ¿Nueva ruta pública de API? Agrégala en `helm/values-cpat-api-cert.yaml` → `ingress.hosts[0].paths`.  
> ¿Una página solo del front? No la pongas en el Ingress de la API.

---

## 6. Qué hace el pipeline cuando haces push a `cert`

Archivo: `.github/workflows/cpat-api-cert.yaml`  
Corre en el runner `ctw-cpat-cert`. Usa el Environment de GitHub `cert`.

```mermaid
flowchart TD
  P[Push a cert] --> V[¿Están las Variables?]
  V --> B[Construye la imagen y la sube a ECR]
  B --> T[Rellena los #{TOKEN}# de Helm]
  T --> L[¿Quedó algún #{...}# sin llenar? falla]
  L --> C[Baja el chart común]
  C --> CP[Copia el chart para workers]
  CP --> R[Instala o actualiza Redis]
  R --> I[Instala la API]
  I --> D[Apunta el DNS al ALB]
  D --> U[Si un worker quedó trabado, lo suelta]
  U --> W[Instala los 4 workers]
```

### Qué sale de GitHub y qué ya está escrito en Helm

| GitHub Environment `cert` (sensible o de cuenta) | Ya escrito en los values |
|---|---|
| Cuenta AWS, región, nombre de ECR, cluster | `ENVIRONMENT=cert`, timezone, `LOG_CONFIG` |
| Clase de Ingress, host, certificado | URLs públicas de ClaveÚnica |
| Usuario/clave/host de Postgres | Redis: host `redis`, puerto `6379` |
| `JWT_SECRET_KEY` | Buckets `bucket-cpat-cert` |
| Client id/secret de ClaveÚnica | Callback `…/auth/callback` |
| | Llamadas internas: `http://cpat-api:8000` |

Además hay un **Secret del repo** (no Variable): `CTW_INFRA_GITHUB_ACTIONS_TOKEN`. Sirve para clonar el repo de acciones/charts. Sin eso el job no baja `common-helm-chart`.

### Redis

El pipeline instala Redis **antes** que la API, en el **mismo** namespace, con su propio values (`helm/values-cpat-redis-cert.yaml`).  
Si lo borras “para probar”, las colas y el cache se caen. El workflow lo puede recrear, pero no hace falta tentarlo.

> **Si te toca cambiar esto**  
> ¿Nueva Variable sensible? Agrégala al Environment `cert`, al `require` del workflow, al `replace-tokens` y al values como `#{NOMBRE}#`.  
> ¿Una URL que no cambia por cuenta? Escríbela directo en el YAML. No inventes un token “por si acaso”.

---

## 7. Workers: dónde nos pegamos (para no repetirlo)

Queremos **cuatro** releases Helm, misma imagen, comando `python -m cpat_api.worker`.

Nos rompimos tres veces. Las tres por **mezclar el instalador de la API** con el de las colas, o por **dejar que GitHub “rellene” un hueco que no existe**.

```mermaid
flowchart TB
  subgraph uno["1. Token de GitHub"]
    A1["Ponemos #{WORKER_MODULE}#"] --> B1["Esa Variable no existe"]
    B1 --> C1["El campo queda vacío"]
    C1 --> D1["El worker se cae en bucle"]
  end

  subgraph dos["2. El chart de la API"]
    A2["La API sonda /health por HTTP"] --> B2["El worker no tiene HTTP"]
    B2 --> C2["Helm no acepta dos tipos de sonda"]
  end

  subgraph tres["3. Un grep demasiado ansioso"]
    A3["Un comentario decía __WORKER_*__"] --> B3["El job creyó que faltaba sustituir"]
    B3 --> C3["Pipeline rojo · la API ya estaba bien"]
  end
```

Cómo quedó hoy:

1. En el YAML de workers usamos `__WORKER_NAME__`, `__WORKER_MODULE__` y `__QUEUE_NAME__`. El workflow los cambia con `sed` **después** de GitHub.
2. **Antes** de instalar la API, copiamos el chart a `worker-chart`. Los workers se instalan desde esa copia (igual que Redis). Así no heredan el `/health` de gunicorn.
3. Las sondas del worker son un `exec` que solo dice “estoy vivo”. RQ no atiende HTTP.
4. Si un release queda `pending-install`, el workflow lo desbloquea. **Borrar el pod no sirve**: Kubernetes crea otro igual de roto.

```mermaid
flowchart TB
  CH[Chart común] --> COPY[Copia para workers]
  CH --> API["Se aplana y se instala la API"]
  COPY --> WA[worker administración]
  COPY --> WB[worker auditoría]
  COPY --> WC[worker caracterización]
  COPY --> WR[worker reportes]
```

> **Si te toca cambiar esto**  
> ¿Otro worker? Una línea en el array `workers=` del workflow: `"nombre modulo cola"`.  
> ¿El pod entra en CrashLoop? No lo borres en loop. Mira el ConfigMap: `WORKER_MODULE` tiene que ser uno de los cuatro nombres. Si Helm dice `pending-*`, desinstala el release (o deja que el próximo pipeline lo limpie).

---

## 8. Qué ganamos

```mermaid
flowchart LR
  subgraph old["Antes"]
    O1["Varias imágenes"]
    O2["Varias URLs internas"]
    O3["Envoy + WAF + CloudFront"]
    O4["Auth en otro servicio"]
  end
  subgraph now["Cert ahora"]
    N1["Una imagen"]
    N2["Un host público"]
    N3["Solo el ALB"]
    N4["Auth en la misma API"]
  end
  old --> now
```

En el día a día:

- El front apunta **API y web al mismo dominio**.
- El login es una sola historia: una URL, un POST `/auth/login`.
- `git push` a `cert` (en las carpetas que vigila el workflow) construye, pone Redis, API, DNS y workers.
- Hay **menos Variables** en GitHub, así el pipeline no “pasa verde” con un pod vacío.
- En local haces lo mismo: una imagen, `WORKER_MODULE` para cada cola.

---

## 9. Historia corta del código (por si bisecas)

| Commit | En simple |
|---|---|
| `21c4d8a` | Nace el monolito. Se va `projects/`. |
| `a470542` | Compose usable y `/auth/local`. |
| `6fe35ae` | Primer intento de workflow + chart propio. |
| `6e70a42` | Nos pasamos al chart común. Este repo queda en values. |
| `4fd6f22` | El YAML del job de workers era inválido. |
| `a7a037d` | Namespace `cpat-cert` y Redis en el mismo pipeline. |
| `93c98f9` | El deploy actualiza el DNS. |
| `6cbd37e` | Apagamos el redirect HTTPS **dentro** del pod. |
| `dbdae6e` | Callback en el SPA; `redirect_uri` sin recodificar. |
| `258d8ce` | Sondas de worker sin HTTP. |
| `413553c` | Huecos `__WORKER_*__` para que GitHub no los vacíe. |
| `b5dce31` | Chart propio para workers. |
| `696f6ce` | El chequeo mira valores de verdad, no comentarios. |

---

## 10. Por favor, no desarmes esto

Cosas que ya nos costaron y no hay que “limpiar”:

- No vuelvas a levantar Envoy, WAF o CloudFront en cert.
- No apliques el Terraform de DNS del NLB viejo: te pisa el alias bueno.
- No borres Redis ni el namespace `cpat-cert` “para dejar limpio”.
- No pongas otra vez el path `/auth` entero en el Ingress de la API.
- No uses `#{WORKER_MODULE}#`. GitHub lo deja vacío.
- No instales workers con el chart **después** de instalar la API: esa carpeta ya no es el chart limpio.
- No subas `.env` ni `github-env-*.env`.
- Un pod en CrashLoop se recrea solo. Arregla Helm o el ConfigMap.

Para redesplegar: push a `cert` (si tocas `cpat_api/`, `helm/`, `Dockerfile`, el workflow, etc.) o dispara el workflow a mano.

---

## 11. Dónde mirar

| Quieres… | Abre… |
|---|---|
| Entender el pipeline | `.github/workflows/cpat-api-cert.yaml` |
| Rutas públicas y env de la API | `helm/values-cpat-api-cert.yaml` |
| Colas | `helm/values-cpat-api-worker-cert.yaml` |
| Redis | `helm/values-cpat-redis-cert.yaml` |
| Arranque Flask | `cpat_api/app.py` |
| Login | `cpat_api/auth.py` |
| Entrada de workers | `cpat_api/worker.py` |
| Imagen y local | `Dockerfile`, `docker-compose.yml` |

La infra (VPC, EKS, RDS) está documentada en `infra-ctw-cpat/ctw-cpat-cert/README.md`. Esta guía es **solo de la aplicación**.

Si algo de este texto choca con el código, **gana el código** y hay que actualizar la guía. Mejor una corrección chica que un mito.
