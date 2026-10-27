# Guía del desarrollador

El negocio de CPAT no cambió: un funcionario entra con ClaveÚnica, elige su institución (en el código se llama OAE: organismo de la administración del Estado) y un perfil, y desde ahí trabaja periodos, fichas, cargas, documentos y reportes.

Lo que sí es nuevo es **cómo está empaquetado**. Hay dos repositorios y, en ambos, la rama de trabajo es **`cert`**:

| Repositorio | Qué vas a encontrar |
|---|---|
| `cpat-ms-backend-api` | Un solo proceso Flask. Todas las rutas HTTP de negocio salen de acá, en el puerto **8000**. |
| `frontend/` en este repo | La aplicación web (Nuxt 3), al lado de `backend/`. El workflow `cpat-front-cert` la despliega solo si cambia `frontend/`. |
| `cpat-front` | El mismo front, en su repo, que sigue desplegando en paralelo. |

Un host, un archivo `.env`, un Swagger. Si venías de varios microservicios, ya no hay ocho contenedores ni los puertos 8001 a 8007. Si el front o un script todavía apuntan a `:8001` o a un nombre como `cpat-administracion`, cámbialos para que hablen con este proceso.

```
Dónde estaba el código              Dónde se trabaja ahora
projects/<modulo>/<modulo>/   →     backend/modules/<modulo>/
projects/<modulo>/app.py      →     ya no: la aplicación se crea en backend/app.py
un .env por proyecto          →     un .env en la raíz de este repo
poetry en cada projects/      →     poetry una sola vez, en la raíz
Swagger en cada microservicio →     GET /docs en :8000
```

Los archivos `routes/*.py` de cada módulo siguen existiendo. Cambió el paquete de importación: ahora es `backend.modules.administracion…` (y lo mismo para el resto).

| | |
|---|---|
| En tu notebook | `http://127.0.0.1:8000` |
| En el ambiente cert | `https://cpat.cert.digital.gob.cl` |
| Login | `GET /oauth` |
| Swagger | `GET /docs` |
| Front | Todas las `API_*` apuntan a ese host, puerto **8000** |

Los workers (reportes, integración, tareas) usan la **misma** imagen que el API. Lo que cambia es `WORKER_MODULE` (`administracion`, `auditoria`, `caracterizacion`, `reporte`).

Esta página alcanza para levantar el notebook y seguir un cambio. Si en una pantalla aparece un **403** o un menú vacío, antes de agregar un permiso en el front pregunta **qué está midiendo** el API: el perfil, el periodo o el equipo de trabajo. Los identificadores están en la sección 4.

---

## 1. Cómo levantarlo

El API corre en tu máquina, Redis en Docker y Postgres es el de cert (el del `.env`). Así ves usuarios, instituciones y periodos de verdad.

### 1.1 Qué instalar

Python **3.13** (el de `pyproject.toml`; 3.14 puede no tener rueda de WeasyPrint), Poetry, Docker y, en el front, Node 18 y Yarn.

| | Windows | Linux | macOS |
|---|---|---|---|
| Python | 3.13 de python.org, marca PATH | 3.13 (deadsnakes / pyenv). psycopg: `libpq-dev` o `libpq-devel` | `brew install python@3.13`. Apple Silicon: `/opt/homebrew`. Intel: `/usr/local` |
| Poetry | [instalador oficial](https://python-poetry.org/docs/#installation) | igual | igual |
| Docker | Docker Desktop | engine + plugin compose | Docker Desktop. En Apple Silicon no fijes `platform: linux/amd64` (Redis `7-alpine` ya es multi-arch) |
| WeasyPrint | [docs oficiales](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html) | `libpango-1.0-0 libpangocairo-1.0-0 libgdk-pixbuf-2.0-0` | `brew install pango gdk-pixbuf libffi` |
| Proceso del API | **waitress** (gunicorn no hace fork) | gunicorn | gunicorn |

### 1.2 Rama y `.env`

```bash
git checkout cert
```

Lo mismo en `frontend/` (y en el repo `cpat-front`, que sigue en paralelo).

El `.env` no se versiona. Te lo entregan aparte: pégalo en `scripts/env.local` (tampoco va a git). El script lo escribe en `.env`. No hace falta la CLI de AWS ni un perfil.

La base entra solo con estas variables:

| Variable | Qué es |
|---|---|
| `DB_HOST` | Host que te pasaron |
| `DB_PORT` | Puerto (suele ser `5432`) |
| `DB_USER` | Usuario |
| `DB_PASS` | Clave |
| `DB_DATABASE` | `cpat` |

Si ese host está en la red interna, conéctate a la VPN antes de levantar. Con las variables alcanza: no hay otro paso para la base.

S3, solo si vas a subir o bajar archivos. Te entregan dos llaves; van en el mismo archivo:

| Variable | Qué es |
|---|---|
| `AWS_ACCESS_KEY_ID` | Llave de acceso |
| `AWS_SECRET_ACCESS_KEY` | Llave secreta |
| `AWS_REGION` | `us-west-2` |

No pongas `AWS_PROFILE`. El API lee esas variables y no usa un login de consola. Quien no tiene consola pega las dos llaves en `scripts/env.local`. Quien sí tiene perfil en esta máquina las deja vacías: `scripts/dev_up.py` las completa al escribir el `.env` (vencen; vuelve a correr el script). El encabezado del `.env` generado dice cuál de los dos caminos quedó. Si el archivo que pegaste trae `AWS_PROFILE`, el script no lo copia.

También van en el archivo `JWT_SECRET_KEY` (el texto que te entregaron) y, si vas a probar ClaveÚnica, `CLAVE_UNICA_CLIENT_ID` y `CLAVE_UNICA_CLIENT_SECRET`. `BASE_URL` termina en `/`: el redirect concatena `auth/callback` y, si falta la barra, la URL queda mal armada.

El script traduce nombres viejos (`CU_*` → `CLAVE_UNICA_*`, `DB_PASSWORD` → `DB_PASS`), deja Redis en `127.0.0.1:6380`, pone `ENVIRONMENT=local`, `FORCE_HTTPS=false` y el slash final de `BASE_URL`. Escribe el `.env` con esos nombres. Si el archivo que pegaste trae claves que el backend no lee, las lista en `.not.env.for.delete` (solo el nombre, sin el valor) para que las borres a mano.

Para crear el archivo vacío: `python3 scripts/dev_up.py --init`.

### 1.3 Arranque

| Equipo | Comando |
|---|---|
| macOS (Intel o Apple Silicon) | `python3 scripts/dev_up.py --stack host-env-db` |
| Linux | `python3 scripts/dev_up.py --stack host-env-db` |
| Windows | `py -3 scripts\dev_up.py --stack host-env-db` |

Si en macOS `python3` es el del sistema, usa `python3.13`. Homebrew queda en `/opt/homebrew` (Apple Silicon) o `/usr/local` (Intel). Los paquetes son los mismos: `pango`, `gdk-pixbuf`, `libffi`.

El script detecta el equipo. En Windows arranca waitress; en Linux y macOS, gunicorn. Avisa si falta pango o libpq. En Apple Silicon no fijes `platform: linux/amd64`: Redis `7-alpine` ya es multi-arch.

Redis queda en Docker (desde tu máquina, puerto `6380`). El API queda en http://127.0.0.1:8000, contra el Postgres del `.env`.

`DB_PORT=5433` es solo la Postgres vacía de Docker (`--postgres local` o las opciones que dicen “Postgres de Docker”). Si la tuya ya escucha en `5432`, ese valor va en `scripts/env.local`. Ese archivo gana sobre el `.env` de una corrida anterior. `--stack host-env-db` no lo cambia.

### 1.4 Front

```bash
cd frontend
cp .env.example .env
yarn install
yarn dev
```

En Windows, en lugar de `cp`: `copy .env.example .env`.

`.env.example` ya deja todas las `API_*` en `http://127.0.0.1:8000`. No las partas en varios hosts. La web queda en http://localhost:3000. Necesitas Node.js 18 o 20 y Yarn: el lockfile del repo es `yarn.lock`. `npm install` también instala, porque `.npmrc` lleva `legacy-peer-deps=true` (DevTools pide un Nuxt más nuevo que el 3.7 de este proyecto). No subas un `package-lock.json` ni reemplaces el `yarn.lock` con uno generado en tu máquina.

### 1.5 Entrar

El login de negocio es **`GET /oauth`**. La web llama a `/oauth` (entra por `/auth/forward`) y el API habla con ClaveÚnica. ClaveÚnica vuelve a `CLAVE_UNICA_REDIRECT_URI`, que es del **API**:

`http://127.0.0.1:8000/callback/claveunica`

El API redirige a `{BASE_URL}auth/callback?token=&rut=`. En el notebook, ClaveÚnica casi nunca tiene registrado ese localhost.

El atajo es `POST /auth/local`. Solo responde si `ENVIRONMENT=local` (o `dev` / `devel`). En el cluster es 404. No hay `POST /auth/login`.

La web no tiene un formulario para ese POST. Lee `token` y `rut` de la dirección `/auth/callback` y recién ahí pide `GET /usuarios/{rut}`.

```bash
curl -s -X POST http://127.0.0.1:8000/auth/local \
  -H 'Content-Type: application/json' \
  -d '{"rut":"RUT_ACTIVO"}'
```

`RUT_ACTIVO` es un usuario con estado activo en `cpat.usuarios`. Con el `token` que devolvió el API, abre:

`http://localhost:3000/auth/callback?token=EL_TOKEN&rut=RUT_ACTIVO`

### 1.6 Cuando ya entraste

| Dirección | Qué ves |
|---|---|
| http://127.0.0.1:8000/health | El proceso está vivo |
| http://127.0.0.1:8000/docs | Swagger. Si la página queda en blanco, es la política CSP: `backend/swagger_policy.py`. No apagues Talisman |
| http://localhost:3000/auth/callback?token=&rut= | La web guarda la sesión y pide el usuario |
| http://localhost:3000/auth/profile | El selector de institución y perfil |

Si el callback te manda a `/auth/error`, el RUT no está activo en la base o el `token` no llegó en la dirección.

Antes de pedir ayuda, revisa esto:

- [ ] `scripts/env.local` con `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASS` y `DB_DATABASE`
- [ ] Si el host es interno, la VPN ya está conectada
- [ ] `python3 scripts/dev_up.py --stack host-env-db`
- [ ] `JWT_SECRET_KEY` en ese archivo
- [ ] `BASE_URL` termina en `/`
- [ ] `CLAVE_UNICA_REDIRECT_URI` apunta al API (`…/callback/claveunica`), no a Nuxt
- [ ] En el front, todas las `API_*` son `http://127.0.0.1:8000`
- [ ] Redis en el puerto **6380**
- [ ] Si vas a subir archivos: `AWS_ACCESS_KEY_ID` y `AWS_SECRET_ACCESS_KEY` en el mismo archivo

No copies dumps de producción o de cert al notebook. No subas al git el `.env`, `scripts/env.local`, contraseñas, JWT ni llaves. No corras `pytest`, `TRUNCATE` ni un reset de migraciones contra la base con la que está trabajando alguien. No abras el grupo de seguridad de la base a internet.

### 1.7 Migraciones

Las tablas del esquema `cpat` se migran con Alembic desde `backend/modules/migracion/migrations`. Hay una sola cadena. El head actual es `e17fbdb43b5e`. La revisión `f8fcdc9d6523` continúa `2316865e1329` con los cambios de `url_path` que ya estaban en este módulo. El archivo de cada cambio queda en `versions/`. Los CSV que esas revisiones leen están en `sql_scripts/data`, al lado. El driver es `psycopg2-binary` (`requirements.txt` de esa carpeta).

El arranque de todos los días ya aplica lo pendiente. `python3 scripts/dev_up.py --stack host-env-db` corre `alembic upgrade head` contra el Postgres del `.env` y después levanta el API. En Windows el mismo script es `py -3 scripts\dev_up.py --stack host-env-db`. `--no-migrate` se lo salta. La base vacía de Docker (`--postgres local`) no entra en esa cadena.

En cert, el workflow `cpat-api-cert` hace el mismo `alembic upgrade head` desde `backend/modules/migracion/migrations`, contra la base del Environment, y solo si termina bien sigue el deploy. El runner no tiene `python3-venv`, así que ese paso corre dentro de la imagen `python:3.13`. El usuario de la base no puede crear el esquema: si `cpat` ya existe, no se intenta de nuevo. Si la base ya tiene `url_path` en `cpat.modulos`, se marca la revisión `f8fcdc9d6523`, no se repiten esas revisiones y se sigue hasta el head. Una revisión ya aplicada no se vuelve a ejecutar.

Para una revisión nueva, entra a `backend/modules/migracion/migrations`, crea un virtualenv, instala `requirements.txt` y exporta las mismas `DB_*` del `.env`:

```bash
cd backend/modules/migracion/migrations
alembic revision -m "descripcion"
alembic upgrade head
alembic downgrade -1
```

`revision` deja el archivo nuevo. Ahí escribes `upgrade` y `downgrade`. `upgrade head` aplica lo pendiente. `downgrade -1` deshace solo la última. El workflow de cert no hace downgrade. No edites una revisión que ya corrió en cert: el siguiente cambio es un archivo nuevo.

`backend/modules/migracion/` es el módulo HTTP del producto. Las revisiones del esquema no van en esa carpeta.

Para comprobar el ciclo crear, aplicar y deshacer, sin usar la base del `.env` ni la de cert:

| Equipo | Comando |
|---|---|
| macOS (Intel o Apple Silicon) y Linux | `python3 scripts/db_migration_check.py` |
| Windows | `py -3 scripts\db_migration_check.py` |

Hace falta Docker. El script levanta una Postgres desechable, marca el head actual, crea una revisión de prueba, la aplica, comprueba la tabla, la deshace y borra el archivo y el contenedor. No lee `scripts/env.local` ni el `.env`.

---

## 2. Otras formas del mismo comando

Sin flags, si hay terminal, el script pregunta. El de la sección 1 es el que muestra el producto.

```bash
python3 scripts/dev_up.py --help
```

| Qué quieres | Comando | Qué vas a ver |
|---|---|---|
| API en tu máquina + Postgres del `.env` | `--stack host-env-db` | Usuarios y perfiles de cert |
| API en tu máquina + base Docker | `--stack host-local-db` | Schema `cpat` vacío. El login no encuentra un RUT |
| API y Redis en Docker, Postgres del `.env` | `--stack docker-env-db` | El contenedor no usa la VPN de tu máquina |
| Todo en Docker | `--stack docker` | Redis + API + schema vacío |
| Solo escribir el `.env` | `--stack prepare` | No arranca el API |
| También las colas | agrega `--workers` | Misma imagen, otro comando |

`--postgres local` es el atajo de `host-local-db` (puerto del host **5433**, para no pisar un Postgres que ya tengas en 5432). `--postgres env` es el atajo de `host-env-db`. `--check` prueba Redis y la base y no arranca el API. `--init` crea `scripts/env.local` vacío. `--from ruta` lee otro archivo `KEY=value`.

La base de Docker solo ejecuta `CREATE SCHEMA cpat`. Sirve si quieres un Postgres propio, no para ver instituciones ni perfiles.

Si dejas el API dentro de Docker, Compose reescribe `REDIS_*` a `cpat-redis:6379` para que el contenedor no intente `127.0.0.1`. Ese contenedor no ve la VPN de tu máquina: si la base no responde, vuelve a `--stack host-env-db`.

---

## 3. Dónde está el código

```
cpat-ms-backend-api/
  backend/app.py              # Arranca Flask y registra todos los módulos
  backend/wsgi.py             # Lo que ejecutan gunicorn (Linux/macOS) o waitress (Windows)
  backend/auth_local.py       # Atajo de login solo en el notebook
  backend/swagger_policy.py   # Cómo se publica /docs y qué CSP usa
  backend/modules/
    autenticacion/            # /oauth  /callback/claveunica  /refresh
    administracion/           # instituciones, usuarios, perfiles, periodos, grupos
    caracterizacion/          # formulario de procedimientos, integración
    transaccion/              # cargas y validación
    contenido/                # documentos y ayuda
    reporte/                  # reportes en segundo plano
    auditoria/
    migracion/                # Rutas HTTP y la cadena Alembic del esquema
  backend/workers/            # Colas Redis: mismo código, cambia WORKER_MODULE
  backend/shared/             # Código compartido: Postgres, JWT, ClaveÚnica, logs, periodos (backend.shared.*)
  backend/helm/               # Values del API, workers, Redis y smoke
  backend/modules/migracion/migrations/   # Única cadena Alembic del esquema cpat
  docker/backend/             # Imagen del API, entrypoint y Postgres local
  docker/frontend/            # Imagen del front (Dockerfile y nginx)
  scripts/dev_up.py           # El comando de la sección 1
  scripts/db_migration_check.py
  tests/                      # unittest; no usan la base con la que trabaja el equipo
```

Un módulo típico (administración es el más fácil de seguir):

```
backend/modules/administracion/
  routes/administracion.py    # Recibe el HTTP (ruta, JWT, cabeceras)
  endpoints/*.py              # Arma el JSON (por ejemplo los roles de /usuarios/<rut>)
  models/db_manager_*.py      # Habla con Postgres
  utils/queries.py            # El SQL
  validations/                # Validación de entrada
```

Los imports van como `backend.modules.administracion…`. Hay **una** fábrica de la aplicación: `backend/app.py`.

Antes cada módulo era un servicio con su propio host y su propio puerto (8001 a 8007). El front partía `API_CARAC`, `API_USUARIOS`, `API_TRANSAC` y el resto en direcciones distintas. Ahora todas esas rutas salen del mismo proceso, en el puerto **8000**:

| Antes | Ahora |
|---|---|
| `cpat-administracion:8001/usuarios` | `http://127.0.0.1:8000/usuarios` |
| servicio de caracterización `/caracterizacion` | el mismo host, `/caracterizacion` |
| servicio de transacciones, contenidos, reportes, auditoría | el mismo host, el mismo prefijo de ruta |
| un `.env` y un Swagger por servicio | un `.env` y `GET /docs` |

El navegador sigue pidiendo la misma ruta (`/usuarios`, `/caracterizacion/formulario/pregunta/…`). Cambia el host: ya no hay un servicio al lado de otro. `backend/app.py` registra cada módulo y la petición entra directo a su `routes/`.

Así entra una persona a la aplicación:

```
Navegador
  → GET /oauth                         autenticacion/routes/autenticacion.py
  → ClaveÚnica (el usuario se identifica)
  → GET /callback/claveunica           el mismo archivo; el API firma un JWT de 4 horas
  → redirect a {BASE_URL}auth/callback?token=&rut=
La aplicación web guarda la sesión
  → GET /usuarios/{rut}                administración: qué instituciones y perfiles tiene ese RUT
  → /auth/profile                      elige institución (OAE) y perfil
  → el resto de pantallas              envían cabeceras rut, oae y perfil
```

El token de acceso dura **4 horas** porque el redirect **no** envía `refresh_token` a la aplicación web. Eso está en `backend/app.py`. Existe `POST /refresh`, pero pide el refresh token, que en este flujo no llega al navegador.

Para **cualquier** pantalla después del login puedes seguir la misma cadena:

1. En el front, la página vive en `pages/…` y llama a un archivo en `services/…`.
2. Ese service hace axios contra `API_*` más el path (todas las `API_*` son el mismo host).
3. En el API busca la ruta: `@blp.route('/ese-path')` dentro de `backend/modules`.
4. La ruta llama a un `*Endpoints`, que llama a un `db_manager_*`, que usa `queries.py`.

Ejemplo: “qué perfiles puedo elegir al entrar”.

| Capa | Archivo | Qué hace |
|---|---|---|
| Pantalla | `frontend/pages/auth/profile/index.vue` | Muestra las tarjetas de perfil |
| Sesión | `frontend/stores/session.store.js` (`userInfoFormatted`) | Guarda lo que trajo el API |
| Llamada HTTP | `frontend/services/auth/auth.service.js` | `GET /usuarios/{rut}` |
| Ruta | `backend/modules/administracion/routes/administracion.py` | Recibe el GET |
| Armado | `…/endpoints/users_endpoints.py` | Deja `roles[].perfiles` |
| SQL | `…/utils/queries.py` (`get_user_permissions_query`) | Lee usuario, institución y perfil |

El catálogo de perfiles (el ABM de administración, no el picker de login) es `GET /perfiles` → `db_manager_profiles.py`. Solo lista perfiles que tengan algún módulo con `mostrar`. Los identificadores del producto son: 1 administrador, 2 coordinador de transformación digital (CTD), 3 autoridad institucional, 4 editor, 6 invitado general, 7 invitado institucional, 8 apoyo. **No existe el id 5**; es el catálogo, no un recorte de este ambiente.

El contador de equipo (`teamCount`) suma personas con perfil **3, 4 u 8**. El administrador (1) y el invitado general (6) no arman equipo: no se les aplica esa regla.

### Front

```
frontend/
  pages/                 # Una carpeta ≈ una zona del menú
    auth/                # callback, elección de perfil, error, cierre de sesión
    home/ management/ records/ transactions/ reportes/ …
  services/              # Una llamada axios por recurso (users, periods, records, …)
  stores/                # Pinia; la sesión está en session.store.js
  components/
  composables/usePolicie.js   # Quién ve cada ítem del menú y quién arma equipo
  .env                   # API_DEV_PROXY = http://localhost:8000 (solo lo usa yarn dev)
```

| Lo que ves | Dirección en el navegador | A qué pega el API |
|---|---|---|
| Vuelta de ClaveÚnica | `/auth/callback` | El API ya redirigió con `token` y `rut` |
| Elegir perfil | `/auth/profile` | `GET /usuarios/{rut}` |
| Reportes | **`/reportes`** | El axios usa `/reports`. En el cluster, `/reports` lo atiende el API, no el front |
| Nómina | `/records` | Módulo de caracterización |

El front no inicia sesión en ClaveÚnica: el login va a `API_OAUTH/oauth` y el client vive en el API (`CLAVE_UNICA_*`). El front no tiene URLs en `runtimeConfig.public`: llama al API con rutas relativas (`utils/apiBase.js`), porque en cert comparten host, y en `yarn dev` el `devProxy` de `nuxt.config.ts` las reenvía a `API_DEV_PROXY`. El logout va a `/auth/logout-claveunica`: en cert lo redirige nginx (`docker/frontend/nginx.conf`) y en local una `routeRules` de `$development`.

La pantalla `/auth/access-denied` **cierra la sesión**. Un 403 de negocio (por ejemplo fechas de periodo que se solapan, o “no eres administrador”) tiene que mostrarse en la misma pantalla, no mandar a access-denied.

### Datos

| Pieza | Dónde vive | Nota |
|---|---|---|
| Tablas | Schema `cpat` (`search_path=cpat`) | Es el mismo esquema de siempre |
| Conexiones | `backend/shared/db_connector` (pool) | `DB_PORT` es el de Postgres, no el puerto del API |
| Caché | Redis | Los listados de administración se cachean un rato. **No** se cachea `/estado-periodo` |
| Archivos | Un bucket S3 (`S3_BUCKET_NAME`) | Prefijos: `documentos/`, `transacciones/`, `plantillas/`, `reports/`, … |
| Periodos | `POST /periodos` | No pueden existir dos ventanas a la vez. Un 403 por fechas que se solapan es la regla, no un error de la API |

---

## 4. Cómo se sigue el proyecto

La rama de trabajo, en los dos repos, es `cert`. Un cambio de pantalla o de ruta se deja ahí.

Un pedido recorre la misma cadena de arriba: `pages/` → `services/` → `@blp.route` en `backend/modules` → `queries.py`.

| Si el pedido es… | Empieza acá | Qué cuidar |
|---|---|---|
| Una ruta HTTP nueva | `routes/` del módulo. Si es un módulo nuevo, regístralo en `app.py` | Las cabeceras siguen siendo `rut`, `oae` y `perfil` |
| Un 403 o un permiso | `check_permission` y las filas de `cpat.perfiles` / accesos | No agregues una política solo en el front |
| Texto o menú de la web | `pages/` y `usePolicie` | Access-denied borra la sesión |
| Una consulta SQL | `models/` y `utils/queries.py` | Schema `cpat` |
| Un cambio de tablas | `backend/modules/migracion/migrations` (sección 1.7) | Revisión nueva. No edites una que ya corrió |
| Un trabajo largo (reporte, RNT) | Worker con `WORKER_MODULE` y la cola en Redis | Misma imagen Docker que el API |
| Swagger en blanco | `backend/swagger_policy.py` | No apagues Talisman |
| Rutas del cluster | `backend/helm/values-cpat-api-cert.yaml` | El API publica `/oauth` y `/callback/claveunica` |

El esquema de las tablas vive en `backend/modules/migracion/migrations` (sección 1.7). Este API no corre `flask db upgrade` dentro del proceso. El notebook y el workflow de cert ejecutan `alembic upgrade head` antes de servir.

Los tests de este repo no usan la base con la que trabaja el equipo:

```bash
python3 -m unittest tests.test_auth_module tests.test_swagger_ui tests.test_dev_up tests.test_libs_alignment
```

El workflow `.github/workflows/cpat-api-cert.yaml` corre si el push a `cert` toca `backend/` (incluye `backend/shared/`, `backend/helm/` y `backend/modules/migracion`), `docker/backend/` o `pyproject.toml`. Un cambio de esta guía, de scripts o del `docker-compose.yml` de la raíz no redespliega el cluster. Si hace falta un run igual: Actions → cpat-api-cert → Run workflow. Las claves viven en el Environment `cert` de GitHub, no en el repositorio.

No hay un segundo login. El módulo de autenticación es `backend/modules/autenticacion`: `GET /oauth`, `GET /callback/claveunica` y `POST /refresh`.
