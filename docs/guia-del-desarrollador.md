# Guía del desarrollador · hoja de ruta

Cómo entrar al código, recorrerlo y saber dónde tocar. El negocio es CPAT: el funcionario entra con ClaveÚnica, elige institución (OAE) y perfil, y opera periodos, fichas, cargas, documentos y reportes.

Hay **dos repos**, rama **`cert`** en ambos:

| Repo | Qué es |
|---|---|
| `cpat-ms-backend-api` | Un proceso Flask. Todo el HTTP de negocio sale de acá, puerto **8000**. |
| `cpat-front` | SPA Nuxt 3. No habla con ClaveÚnica: manda al API `GET /oauth`. |

Un host, un `.env`, un Swagger. No hay ocho microservicios ni puertos 8001–8007.

---

## 1. Orden de lectura (no saltear)

Hacé esto en este orden. El [mapa del sistema](mapa-del-sistema.md) es el atlas; esta guía es el camino.

| Paso | Qué | Para qué |
|---|---|---|
| 1 | Esta página hasta el §4 | Entender el árbol y cómo viaja un request |
| 2 | [bienvenida.md](bienvenida.md) | Dónde quedó cada módulo (`projects/…` → `backend/modules/…`) |
| 3 | Levantar el API (§5) y abrir `/docs` | Ver las rutas vivas |
| 4 | Seguir **un** flujo de punta a punta (§6) | Login o “listar usuarios”: ruta → endpoint → SQL |
| 5 | Front: `pages/` → `services/` → mismo host :8000 | Cerrar el circuito SPA |
| 6 | [mapa-del-sistema.md](mapa-del-sistema.md) §3 y §9 | Casos de uso y fichas cuando ya sabés caminar |
| 7 | [local-env.md](local-env.md) / [cert-refactor.md](cert-refactor.md) | Laptop fino o cluster; no al principio |

Si un 403 o un menú vacío aparece, no inventes políticas. Primero preguntá **qué mide** el gate (perfil, periodo, equipo). Perfiles: [mapa §2](mapa-del-sistema.md#2-actores).

---

## 2. Primer día en el laptop

```bash
git clone <cpat-ms-backend-api> && cd cpat-ms-backend-api && git checkout cert
./scripts/dev-up.sh          # menú: Docker, API en el host, tu Postgres, workers
```

Windows: `scripts\dev-up.cmd`. El `.env` **no va a git**. Si te pasaron uno, pegalo en `scripts/env.local` (también gitignored). Detalle de stacks: [local-env.md](local-env.md).

Cuando el API responde:

| URL | Qué confirma |
|---|---|
| http://127.0.0.1:8000/health | El proceso está vivo |
| http://127.0.0.1:8000/docs | Swagger (si queda en blanco: `backend/swagger_policy.py`, CSP + CDN) |

Login de negocio: `GET /oauth` (ClaveÚnica). En el laptop, si ClaveÚnica no tiene localhost: `POST /auth/local` (`ENVIRONMENT=local`). En el cluster esa ruta es 404.

Front, **otro** clone, misma rama `cert`:

```bash
cd cpat-front
cp .env.example .env    # API_* = http://127.0.0.1:8000
yarn install && yarn dev
```

El SPA queda en http://localhost:3000. Todas las `API_*` apuntan a **un** host. `BASE_URL` del API debe terminar en `/` (el redirect concatena `auth/callback`).

---

## 3. Árbol del API (dónde se trabaja)

```
cpat-ms-backend-api/
  backend/app.py              # factory: registra todos los blueprints
  backend/wsgi.py             # gunicorn / waitress
  backend/auth_local.py       # solo laptop
  backend/swagger_policy.py   # /docs + CSP
  backend/modules/
    autenticacion/            # /oauth  /callback/claveunica  /refresh
    administracion/           # instituciones, usuarios, perfiles, periodos, grupos
    caracterizacion/          # formulario PA, integración, filtro-pa
    transaccion/              # cargas y validación
    contenido/                # documentos, ayuda
    reporte/                  # jobs + worker
    auditoria/
    migracion/
  backend/workers/            # RQ: mismo código, WORKER_MODULE=…
  libs/                       # db-connector, jwt, claveunica, log-connector, …
  helm/values-cpat-api-cert.yaml
  scripts/dev_up.py
  tests/                      # unittest; no corren contra la RDS de trabajo
```

Un módulo típico (administración es el más claro):

```
backend/modules/administracion/
  routes/administracion.py    # HTTP: @blp.route, JWT, headers
  endpoints/*.py              # arma la respuesta (ej. roles[] de /usuarios/<rut>)
  models/db_manager_*.py      # habla con Postgres
  utils/queries.py            # SQL
  validations/                # marshmallow
```

Imports: `backend.modules.<modulo>…`. La factory es **una**: `backend/app.py`.

---

## 4. Cómo viaja un request

```
Navegador
  → GET /oauth                         autenticacion/routes/autenticacion.py
  → ClaveÚnica
  → GET /callback/claveunica           mismo archivo; emite JWT (4 h)
  → redirect {BASE_URL}auth/callback?token=&rut=
SPA guarda sesión
  → GET /usuarios/{rut}                administracion (perfiles de ese RUT)
  → /auth/profile                      elige OAE + perfil
  → el resto de pantallas              header rut / oae / perfil
```

El access dura **4 horas** porque el redirect **no** manda `refresh_token` al SPA (`backend/app.py`). `POST /refresh` existe, pero pide refresh token.

Para **cualquier** pantalla después del login:

1. Front: `pages/…` dispara un `services/…/*.service.js`.
2. Ese service pega a `API_*` + path (hoy todas las `API_*` son el mismo host).
3. En el API: `rg "@blp.route('/ese-path" backend/modules`.
4. La ruta llama un `*Endpoints` → `db_manager_*` → `queries.py`.

Ejemplo concreto — “qué perfiles puedo elegir”:

| Capa | Archivo |
|---|---|
| SPA picker | `cpat-front/pages/auth/profile/index.vue` |
| Sesión | `cpat-front/stores/session.store.js` (`userInfoFormatted`) |
| HTTP | `cpat-front/services/auth/auth.service.js` → `GET /usuarios/{rut}` |
| Ruta | `backend/modules/administracion/routes/administracion.py` |
| Armado | `…/endpoints/users_endpoints.py` (`roles[].perfiles`) |
| SQL | `…/utils/queries.py` (`get_user_permissions_query`) |

Catálogo de perfiles (ABM): `GET /perfiles` → `db_manager_profiles.py`. Solo lista filas con módulo `mostrar`. IDs de producto: 1 admin, 2 CTD, 3 autoridad, 4 editor, 6 invitado general, 7 invitado institucional, 8 apoyo. **No hay id 5.**

---

## 5. Árbol del front (cómo entrar)

```
cpat-front/
  pages/                 # una carpeta ≈ una zona del menú
    auth/                # callback, profile, error, logout
    home/ management/ records/ transactions/ reportes/ …
  services/              # un axios por recurso (users, periods, records, …)
  stores/                # Pinia; la sesión vive en session.store.js
  components/
  composables/usePolicie.js   # gates de menú / equipo
  .env                   # API_BASE y API_OAUTH = :8000
```

Rutas de menú que suelen confundir:

| Pantalla | Path del SPA | API |
|---|---|---|
| Login | `/auth/callback` | el API ya redirigió con `token` y `rut` |
| Perfil | `/auth/profile` | `GET /usuarios/{rut}` |
| Reportes | **`/reportes`** | `API_REPORTES` + `/reports` (el Ingress `/reports` es del API) |
| Nómina | `/records` | caracterización |

`/auth/access-denied` **cierra la sesión**. Un 403 de negocio (solape de fechas, NotAdmin) tiene que verse en la pantalla, no mandarse ahí.

Equipo de trabajo: `teamCount` cuenta perfiles **3, 4 y 8**. Admin (1) e invitado general (6) no arman equipo.

---

## 6. Datos (sin tocar a ciegas)

| Pieza | Dónde |
|---|---|
| Schema | `cpat` (`search_path=cpat`) |
| Pool | `libs/db-connector` (`ThreadedConnectionPool`). `DB_PORT` es Postgres, no el de gunicorn |
| Cache | Redis. Listados admin `list:{instituciones,usuarios,perfiles,…}`. **No** cachear `/estado-periodo` |
| Archivos | Un bucket (`S3_BUCKET_NAME`). Prefijos `documentos/`, `transacciones/`, `plantillas/`, `reports/`, … |
| Periodos | No hay dos ventanas a la vez: `POST /periodos` 403 por solape es la regla |

No corras `pytest` / `TRUNCATE` / migrate-reset contra la base con la que trabaja alguien. Los tests de este repo son `unittest` y no necesitan RDS:

```bash
python3 -m unittest tests.test_auth_module tests.test_swagger_ui tests.test_dev_up tests.test_libs_alignment
```

---

## 7. Qué cambiar según el pedido

| Pedido | Empezá acá | Cuidado |
|---|---|---|
| Nueva ruta HTTP | `routes/` del módulo + registro si es blueprint nuevo en `app.py` | Mismo contrato de headers (`rut`, `oae`, `perfil`) |
| Permiso / 403 | `check_permission` + fila en `cpat.perfiles` / accesos | No “inventar” una política en el front |
| Texto o menú del SPA | `pages/` + `usePolicie` | Access-denied borra sesión |
| Query SQL | `models/` + `utils/queries.py` | Schema `cpat` |
| Job largo | worker `WORKER_MODULE` + cola Redis | Misma imagen que el API |
| Swagger en blanco | `backend/swagger_policy.py` | No apagar Talisman |
| Cluster / Ingress | `helm/values-cpat-api-cert.yaml` | Order 20 = API (`/oauth`, `/callback/claveunica`) |

Push a `cert` en este repo dispara `.github/workflows/cpat-api-cert.yaml`. Secretos: Environment `cert` de GitHub, no el git.

---

## 8. Índice (cuando ya estás adentro)

| Doc | Uso |
|---|---|
| [bienvenida.md](bienvenida.md) | Estructura nueva vs `projects/` |
| [mapa-del-sistema.md](mapa-del-sistema.md) | Actores, UC, secuencias, estados |
| [local-env.md](local-env.md) | VPN, SSO, `.env`, stacks |
| [scripts/README.md](../scripts/README.md) | Python 3.13, Poetry, Windows |
| [cert-refactor.md](cert-refactor.md) | Cluster, ALB, workers |
| [CHANGELOG.md](../CHANGELOG.md) | Qué cambió en el empaque |
| `.env.example` sección A | Variables que sí se usan |
| `cpat-front/.env.example` | Todas las `API_*` al mismo host |

No hay segundo login. No hay `POST /auth/login`. El módulo de autenticación es `backend/modules/autenticacion` (`/oauth`, `/callback/claveunica`, `/refresh`).
