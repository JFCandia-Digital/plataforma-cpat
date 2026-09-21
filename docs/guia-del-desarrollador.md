# Guía del desarrollador

El negocio de CPAT no cambió: un funcionario entra con ClaveÚnica, elige su institución (en el código se llama OAE: organismo de la administración del Estado) y un perfil, y desde ahí trabaja periodos, fichas, cargas, documentos y reportes.

Lo que sí es nuevo es **cómo está empaquetado**. Hay dos repositorios y, en ambos, la rama de trabajo es **`cert`**:

| Repositorio | Qué vas a encontrar |
|---|---|
| `cpat-ms-backend-api` | Un solo proceso Flask. Todas las rutas HTTP de negocio salen de acá, en el puerto **8000**. |
| `cpat-front` | La aplicación web (Nuxt 3). No conversa con ClaveÚnica. Para iniciar sesión llama al API: `GET /oauth`. |

Un host, un archivo `.env`, un Swagger. Si venías de varios microservicios, ya no hay ocho contenedores ni los puertos 8001 a 8007. El detalle de esa mudanza está en [bienvenida.md](bienvenida.md).

---

## 1. En qué orden conviene leer

El [mapa del sistema](mapa-del-sistema.md) es el atlas (casos de uso, secuencias, estados). Cada dibujo es un paso; no hay un grafo único con todas las flechas. Esta página es el camino para no perderse. Te sugerimos este orden:

| Paso | Qué hacer | Qué ganas |
|---|---|---|
| 1 | Esta guía hasta la sección 4 | El árbol de carpetas y cómo viaja un request |
| 2 | [bienvenida.md](bienvenida.md) | Dónde quedó cada módulo (`projects/…` pasó a `backend/modules/…`) |
| 3 | Levantar el API (sección 2) y abrir `/docs` | Ver las rutas que el proceso publica ahora |
| 4 | Seguir **un** flujo de punta a punta (sección 4) | Por ejemplo el login, o listar usuarios: ruta → armado de la respuesta → SQL |
| 5 | En el front: `pages/` → `services/` → el mismo host :8000 | Cerrar el circuito entre pantalla y API |
| 6 | [mapa del sistema](mapa-del-sistema.md), secciones 3 y 9 | Casos de uso y fichas, cuando ya conoces el árbol |
| 7 | [local-env.md](local-env.md) o [cert-refactor.md](cert-refactor.md) | Ajustes finos del notebook o del cluster; no hace falta el primer día |

Si en una pantalla aparece un **403** o un menú vacío, antes de agregar un permiso en el front conviene preguntar **qué está midiendo** el API: el perfil, el periodo o el equipo de trabajo. Los perfiles están descritos en el [mapa, sección 2](mapa-del-sistema.md#2-actores).

---

## 2. Primer día en el notebook

```bash
git clone <cpat-ms-backend-api> && cd cpat-ms-backend-api && git checkout cert
./scripts/dev-up.sh
```

El script abre un menú: todo en Docker, API en tu máquina, tu propio Postgres, o también los workers. En Windows el equivalente es `scripts\dev-up.cmd`.

El archivo `.env` **no se versiona**. Si alguien del equipo te pasó uno, pégalo en `scripts/env.local` (ese archivo tampoco va a git). El detalle de cada opción está en [local-env.md](local-env.md).

Cuando el API ya responde:

| Dirección | Qué te está diciendo |
|---|---|
| http://127.0.0.1:8000/health | El proceso está vivo |
| http://127.0.0.1:8000/docs | Swagger, el listado de rutas. Si la página queda en blanco, la causa habitual es la política de seguridad del navegador (CSP): míralo en `backend/swagger_policy.py` |

El login de negocio es **`GET /oauth`**: el API redirige a ClaveÚnica. En el notebook, si ClaveÚnica no tiene registrado `localhost`, puedes usar el atajo `POST /auth/local` (solo cuando `ENVIRONMENT=local`). En el cluster esa ruta responde 404 a propósito.

El front es **otro** clone, misma rama `cert`:

```bash
cd cpat-front
cp .env.example .env
# Deja API_BASE y API_OAUTH en http://127.0.0.1:8000
yarn install && yarn dev
```

La aplicación web queda en http://localhost:3000. Todas las variables `API_*` apuntan al **mismo** host. En el API, `BASE_URL` tiene que terminar en `/`: el redirect concatena `auth/callback` y, si falta la barra, la URL queda mal armada.

---

## 3. Árbol del API (dónde se trabaja)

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
    migracion/
  backend/workers/            # Colas Redis: mismo código, cambia WORKER_MODULE
  libs/                       # Conexión a Postgres, JWT, ClaveÚnica, logs
  helm/values-cpat-api-cert.yaml
  scripts/dev_up.py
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

---

## 4. Cómo viaja un request (login y después)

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
2. Ese service hace axios contra `API_*` más el path (hoy todas las `API_*` son el mismo host).
3. En el API busca la ruta: `@blp.route('/ese-path')` dentro de `backend/modules`.
4. La ruta llama a un `*Endpoints`, que llama a un `db_manager_*`, que usa `queries.py`.

Ejemplo concreto: “qué perfiles puedo elegir al entrar”.

| Capa | Archivo | Qué hace |
|---|---|---|
| Pantalla | `cpat-front/pages/auth/profile/index.vue` | Muestra las tarjetas de perfil |
| Sesión | `cpat-front/stores/session.store.js` (`userInfoFormatted`) | Guarda lo que trajo el API |
| Llamada HTTP | `cpat-front/services/auth/auth.service.js` | `GET /usuarios/{rut}` |
| Ruta | `backend/modules/administracion/routes/administracion.py` | Recibe el GET |
| Armado | `…/endpoints/users_endpoints.py` | Deja `roles[].perfiles` |
| SQL | `…/utils/queries.py` (`get_user_permissions_query`) | Lee usuario, institución y perfil |

El catálogo de perfiles (el ABM de administración, no el picker de login) es `GET /perfiles` → `db_manager_profiles.py`. Solo lista perfiles que tengan algún módulo con `mostrar`. Los identificadores del producto son: 1 administrador, 2 coordinador de transformación digital (CTD), 3 autoridad institucional, 4 editor, 6 invitado general, 7 invitado institucional, 8 apoyo. **No existe el id 5**; no es un recorte de este ambiente, es el catálogo.

---

## 5. Árbol del front

```
cpat-front/
  pages/                 # Una carpeta ≈ una zona del menú
    auth/                # callback, elección de perfil, error, cierre de sesión
    home/ management/ records/ transactions/ reportes/ …
  services/              # Una llamada axios por recurso (users, periods, records, …)
  stores/                # Pinia; la sesión está en session.store.js
  components/
  composables/usePolicie.js   # Quién ve cada ítem del menú y quién arma equipo
  .env                   # API_BASE y API_OAUTH = http://127.0.0.1:8000
```

Rutas que suelen confundir la primera vez:

| Lo que ves | Dirección en el navegador | A qué pega el API |
|---|---|---|
| Vuelta de ClaveÚnica | `/auth/callback` | El API ya redirigió con `token` y `rut` |
| Elegir perfil | `/auth/profile` | `GET /usuarios/{rut}` |
| Reportes | **`/reportes`** | El axios usa `/reports`. En el cluster, `/reports` lo atiende el API, no el front |
| Nómina | `/records` | Módulo de caracterización |

La pantalla `/auth/access-denied` **cierra la sesión**. Un 403 de negocio (por ejemplo fechas de periodo que se solapan, o “no eres administrador”) tiene que mostrarse en la misma pantalla, no mandar a access-denied.

El contador de equipo (`teamCount`) suma personas con perfil **3, 4 u 8**. El administrador (1) y el invitado general (6) no arman equipo: no se les aplica esa regla.

---

## 6. Datos

| Pieza | Dónde vive | Nota |
|---|---|---|
| Tablas | Schema `cpat` (`search_path=cpat`) | Es el mismo esquema de siempre |
| Conexiones | `libs/db-connector` (pool) | `DB_PORT` es el de Postgres, no el puerto del API |
| Caché | Redis | Los listados de administración se cachean un rato. **No** se cachea `/estado-periodo` |
| Archivos | Un bucket S3 (`S3_BUCKET_NAME`) | Prefijos: `documentos/`, `transacciones/`, `plantillas/`, `reports/`, … |
| Periodos | `POST /periodos` | No pueden existir dos ventanas a la vez. Un 403 por fechas que se solapan es la regla, no un error de la API |

No corras `pytest`, `TRUNCATE` ni un reset de migraciones contra la base con la que está trabajando alguien. Los tests de este repositorio son `unittest` y no necesitan esa base:

```bash
python3 -m unittest tests.test_auth_module tests.test_swagger_ui tests.test_dev_up tests.test_libs_alignment
```

---

## 7. Dónde tocar según el pedido

| Si el pedido es… | Empieza acá | Qué cuidar |
|---|---|---|
| Una ruta HTTP nueva | `routes/` del módulo. Si es un módulo nuevo, regístralo en `app.py` | Las cabeceras siguen siendo `rut`, `oae` y `perfil` |
| Un 403 o un permiso | `check_permission` y las filas de `cpat.perfiles` / accesos | No agregues una política solo en el front |
| Texto o menú de la web | `pages/` y `usePolicie` | Access-denied borra la sesión |
| Una consulta SQL | `models/` y `utils/queries.py` | Schema `cpat` |
| Un trabajo largo (reporte, RNT) | Worker con `WORKER_MODULE` y la cola en Redis | Misma imagen Docker que el API |
| Swagger en blanco | `backend/swagger_policy.py` | No apagues Talisman (la librería de cabeceras de seguridad) |
| Rutas del cluster | `helm/values-cpat-api-cert.yaml` | El API publica `/oauth` y `/callback/claveunica` |

El workflow `.github/workflows/cpat-api-cert.yaml` corre si el push a `cert` toca `backend/`, `libs/`, `helm/`, `docker/`, `Dockerfile` o `pyproject.toml`. Docs, scripts y el compose de la raíz no redespliegan el cluster. Si hace falta un run igual: Actions → cpat-api-cert → Run workflow. Las claves viven en el Environment `cert` de GitHub, no en el repositorio.

---

## 8. El resto de la documentación

| Documento | Cuándo abrirlo |
|---|---|
| [bienvenida.md](bienvenida.md) | Si venías de `projects/` y quieres el mapa de carpetas |
| [mapa-del-sistema.md](mapa-del-sistema.md) | Actores, casos de uso, secuencias y estados (un paso por dibujo) |
| [local-env.md](local-env.md) | VPN, inicio de sesión AWS, `.env` y opciones de arranque |
| [scripts/README.md](../scripts/README.md) | Python 3.13, Poetry y diferencias por sistema operativo |
| [cert-refactor.md](cert-refactor.md) | Cómo está el cluster (balanceador, workers) |
| [CHANGELOG.md](../CHANGELOG.md) | Qué cambió en el empaque |
| `.env.example` sección A | Variables que el API usa de verdad |
| `cpat-front/.env.example` | Todas las `API_*` al mismo host |

No hay un segundo login ni un `POST /auth/login`. El módulo de autenticación es `backend/modules/autenticacion`: `GET /oauth`, `GET /callback/claveunica` y `POST /refresh`.
