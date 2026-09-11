# Cómo quedó cert (y por qué)

Guía de la rama `cert`: qué se cambió, por qué y cómo tocarlo sin deshacer un fix.

Describe **este ambiente**, no un veredicto sobre devel o prod. Allá el diseño (microservicios, Envoy) puede seguir siendo el correcto. Aquí se eligió menos piezas para levantar un cert nuevo.

En los diagramas no aparece la sintaxis `#{TOKEN}#`: en Mermaid el `#` corta el gráfico. En el texto y en los YAML sí se usa tal cual.

Al final de varias secciones: **Si te toca cambiar esto**.

---

## En una frase

En cert la app es **un paquete Flask** (`cpat_api`), **una imagen**, **un host** (`cpat.cert.digital.gob.cl`) y **cuatro workers RQ** con esa misma imagen.  
ClaveÚnica devuelve al **front** (`/auth/callback`); el canje del `code` lo hace la API (`POST /auth/login`).

---

## Dónde estás parado

| Pregunta | Respuesta |
|---|---|
| ¿Qué repo? | Este: `cpat-ms-backend-api` |
| ¿Qué rama? | **`cert`** |
| ¿Dónde corre? | Cluster `eks-cpat-cert-2026`, namespace **`cpat-cert`** |
| ¿URL? | [https://cpat.cert.digital.gob.cl](https://cpat.cert.digital.gob.cl) |
| ¿Quién crea servidores, RDS, ECR? | `infra-ctw-cpat` (`ctw-cpat-cert/`). Este repo **instala la app** (imagen, Helm, DNS del host). |
| ¿Dónde están las contraseñas? | GitHub → Environment **`cert`**. No van a git. `.github/github-env-cpat-api-cert.env` es inventario local (está en `.gitignore`). |

Si vienes de devel/prod: el Ingress y el workflow de **esta** rama no asumen Envoy, WAF ni CloudFront. No los reintroduzcas en cert “para igualar” sin un pedido explícito.

---

## 1. Qué había que resolver en cert

Tres frentes, distintos:

1. **Código.** En este repo el negocio estaba partido en `projects/` (un Poetry / imagen por dominio). El front de cert se configuró contra **un** host. Mantener N backends solo para cert no daba aislamiento real: misma cuenta, mismo cluster, más superficie de deploy.
2. **Plataforma.** Envoy, WAF y CloudFront son el modelo de otros ambientes. En cert el TLS y el ruteo los hace el ALB del Ingress (`cpat-cert-external`). Sumarlos aquí no era requisito del go-live; sí sumaban DNS y fallos más opacos.
3. **Deploy.** El primer chart vivía en este repo. El runner ya instala con `common-helm-chart` + `install-chart` (mismo patrón que Datos). Un chart paralelo se iba a desviar en cada fix.

Objetivo de cert (no de todo CPAT):

> Un paquete, una imagen, un host, un namespace, un workflow.

```mermaid
flowchart LR
  subgraph antes["devel / prod simplificado"]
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

## 2. Decisiones (qué, por qué, qué se rompe si se deshace)

| Decisión | Por qué en cert | Si se deshace, el efecto concreto |
|---|---|---|
| Negocio en el paquete `cpat_api` | Un Flask, módulos adentro. El front de cert pega a un host. | Otra vez N imágenes y N values que hay que alinear a mano. |
| Login en la misma API (`/auth/login`, etc.) | El contrato de `cpat-ms-auth-service` se reimplementó en `cpat_api/auth.py`. En cert no hay sidecar de auth. | Hay que volver a un servicio (y probablemente un proxy) solo para el login. |
| Sin Envoy, WAF ni CloudFront | El ALB del Ingress termina TLS y parte rutas. | Más capas. El Terraform de `7_route53` aún describe el NLB de Envoy: un apply a ciegas **puede pisar** el alias del ALB. |
| Namespace `cpat-cert` (no `cpat`) | Evita leftovers del ns viejo. API y Redis se resuelven por nombre (`redis`). | Workers que no resuelven Redis, o se mezclan con recursos de otro uso del ns `cpat`. |
| Values aquí + `common-helm-chart` en el pipeline | Misma acción `install-chart` que el resto del ecosistema. | Un chart local que hay que mantener en paralelo. |
| Tokens `#{…}#` solo para secretos e IDs de cuenta | `replace-tokens` **deja el valor vacío** si la Variable de GitHub no existe. URLs estables van escritas en el YAML. | Un campo vacío en el ConfigMap (el job puede haber “pasado”). |
| Huecos `__WORKER_*__` + `sed` | Esos nombres **no** son Variables de GitHub. El loop del workflow los sustituye. | `WORKER_MODULE` vacío: el proceso sale con *módulo inválido* y Kubernetes lo reinicia. |
| Copia `worker-chart` | `install-chart` aplana el chart y le copia los values del API (sondas HTTP). | Helm: *may not specify more than 1 handler type* (HTTP + exec). |
| Callback `https://cpat.cert.digital.gob.cl/auth/callback` | Página Vue. Front, ClaveÚnica y `redirect_uri` del token deben ser **el mismo string**. | 404 de gunicorn en la vuelta, o `invalid_grant` si la URI no coincide. |
| `FORCE_HTTPS=false` en el pod | Gunicorn no termina TLS. Talisman redirigía `/health` a HTTPS. | El pod no llega a Ready; un Helm `--atomic` puede revertir el release. |
| UPSERT de DNS en el workflow | El hostname del ALB puede cambiar entre deploys. | El dominio puede quedar apuntando a un balancer que ya no sirve el Ingress. |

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

**Efecto buscado:** el mismo tag de ECR lo usan API y workers *si* el pipeline termina el paso de workers.  
**Costo:** un bug en el proceso HTTP afecta todos los módulos de esa imagen. Se mitiga con 2 réplicas de API y un Deployment por cola (un crash de reportes no tumba gunicorn). No elimina el riesgo de un bug compartido en `libs/` o en el Dockerfile.

### En tu máquina

```bash
cp .env.example .env
docker compose up          # API en localhost:8010
docker compose --profile workers up   # las 4 colas
```

`/auth/local` emite un JWT de Flask **solo** si `ENVIRONMENT` es `local`, `dev` o `devel`. En cert responde 404. El path existe en el Ingress por si alguien prueba; no es un login de producción.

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

  U->>SPA: Entra a la app
  SPA->>CU: authorize, redirect_uri /auth/callback
  CU->>U: Login ClaveUnica
  CU->>ALB: GET /auth/callback con code y state
  Note over ALB: Esa ruta la atiende el front, no la API
  ALB->>SPA: Pagina Vue
  SPA->>API: POST /auth/login
  API->>CU: Canje del code, mismo redirect_uri
  CU-->>API: access_token
  API-->>SPA: token y rut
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
- `/auth/local` (404 en cert; el handler está desactivado)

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
  P[Push a cert] --> V[Valida Variables del Environment]
  V --> B[Construye la imagen y la sube a ECR]
  B --> T[Rellena tokens de interpolacion en Helm]
  T --> L[Si queda un token sin llenar, el job falla]
  L --> C[Baja el chart comun]
  C --> CP[Copia el chart para workers]
  CP --> R[Instala o actualiza Redis]
  R --> I[Instala la API]
  I --> D[UPSERT del DNS hacia el ALB]
  D --> U[Libera workers en pending]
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

El pipeline instala Redis **antes** que la API, en el mismo namespace, con `helm/values-cpat-redis-cert.yaml` (no pasa por `install-chart`, no se aplana).  
Si se borra a mano, caen cache y colas en curso. El próximo workflow puede volver a hacer `upgrade --install`; no restaura jobs que ya se perdieron.

> **Si te toca cambiar esto**  
> ¿Nueva Variable sensible? Agrégala al Environment `cert`, al `require` del workflow, al `replace-tokens` y al values como `#{NOMBRE}#`.  
> ¿Una URL que no cambia por cuenta? Escríbela directo en el YAML. No inventes un token “por si acaso”.

---

## 7. Workers: dónde nos pegamos (para no repetirlo)

Queremos **cuatro** releases Helm, misma imagen, comando `python -m cpat_api.worker`.

En el primer tramo de cert hubo **tres fallos reales** del pipeline/Helm (no de negocio). Causa común: reutilizar el chart ya aplanado de la API, o dejar un hueco que `replace-tokens` vacía.

```mermaid
flowchart TB
  subgraph uno["1. Token de GitHub"]
    A1["Hueco de interpolacion para WORKER_MODULE"] --> B1["No hay Variable con ese nombre"]
    B1 --> C1["El campo queda vacio"]
    C1 --> D1["El worker reinicia en bucle"]
  end

  subgraph dos["2. El chart de la API"]
    A2["La API sonda /health por HTTP"] --> B2["El worker no tiene HTTP"]
    B2 --> C2["Helm no acepta dos tipos de sonda"]
  end

  subgraph tres["3. Un grep demasiado ansioso"]
    A3["Un comentario mencionaba el placeholder"] --> B3["El grep del job dio falso positivo"]
    B3 --> C3["Pipeline rojo, API ya deployed"]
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

## 8. Qué cambió en la práctica (y qué no)

```mermaid
flowchart LR
  subgraph old["Otros ambientes tipico"]
    O1["Varias imagenes de app"]
    O2["Varias URLs internas"]
    O3["Proxy extra Envoy"]
    O4["Auth en otro servicio"]
  end
  subgraph now["Solo cert"]
    N1["Una imagen de app"]
    N2["Un host publico"]
    N3["ALB del Ingress"]
    N4["Auth en cpat_api"]
  end
```

En cert, hoy:

- Front y API se publican en el **mismo dominio**; el ALB parte por path y `group.order`.
- El login SPA usa **una** URI de callback y `POST /auth/login` en esta API.
- Un push a `cert` (si toca los `paths` del workflow) construye la imagen e intenta Redis → API → DNS → 4 workers. Si el job muere a mitad, lo anterior puede haber quedado instalado (pasó: API verde, workers no).
- Menos tokens de interpolación: baja la chance de un ConfigMap vacío. El costo es editar el YAML si cambia una URL “fija”.
- Local replica la idea (una imagen, `WORKER_MODULE` por cola). No replica el ALB ni ClaveÚnica.

No afirma que el monolito sea el destino de prod, ni que Envoy esté “mal”. Es el recorte de **este** ambiente.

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

## 10. Detalles que ya se pagaron y conviene no “limpiar”

No son dogmas de arquitectura; son efectos medidos en este deploy:

- Envoy / WAF / CloudFront no están en el camino de apply de cert. Reponerlos implica DNS, TLS y Helm de nuevo.
- Un `terraform apply` de `7_route53` con el alias del NLB puede **sobrescribir** el A-record que el workflow apunta al ALB.
- Redis y el ns `cpat-cert` los usa la app en caliente. Borrarlos tira colas y cache; no hay restore mágico.
- Path Ingress `/auth` (Prefix) en la API vuelve a mandar `/auth/callback` a gunicorn.
- `#{WORKER_MODULE}#` (token de GitHub) no tiene Variable: el valor queda vacío.
- Después de `install-chart`, el directorio del chart **ya no** es el común: servir workers desde ahí mezcla sondas.
- `.env` y `github-env-*.env` no se commitean.
- Borrar un pod en CrashLoop no cambia el Deployment ni el ConfigMap.

Redesplegar: push a `cert` si el cambio entra en los `paths` del workflow (`cpat_api/`, `helm/`, `Dockerfile`, el yaml del job, etc.), o `workflow_dispatch`. Un cambio solo en `docs/` **no** dispara el deploy.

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
