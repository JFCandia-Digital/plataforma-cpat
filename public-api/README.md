# CPAT API pública

API de **solo lectura** y **sin autenticación** del Catálogo de Procedimientos Administrativos y Tramitaciones
(CPAT). Publica los registros del catálogo, sus transacciones por canal y mes, y las preguntas del formulario que
explican cada campo. Es un servicio independiente del backend (FastAPI, Python 3.13) y no importa nada de
`backend/`.

- Documentación interactiva: `/docs` (Swagger UI) y `/redoc`. Spec: `/openapi.json`, versionada en
  [`openapi/openapi.json`](openapi/openapi.json).
- **El estándar de la API** (nombres, paginación, orden, filtros, envoltorio, errores, caché, headers, límites y
  versionado) está en [docs/convenciones.md](docs/convenciones.md). Este README no lo repite.

## Endpoints

| Endpoint | Qué entrega | Fuente |
|---|---|---|
| `GET /cpat/v1/preguntas-respuestas` | Preguntas del formulario con sus alternativas | `cpat.preguntas`, `cpat.alternativas` |
| `GET /cpat/v1/registros` | Registros del catálogo, con 19 filtros | vista `cpat.v_registros` |
| `GET /cpat/v1/registros/{registro_id}` | Un registro por su `id` | vista `cpat.v_registros` |
| `GET /cpat/v1/instituciones/{codigo_institucion}/registros` | Los registros de una institución (mismos filtros) | vista `cpat.v_registros` |
| `GET /cpat/v1/transacciones` | Transacciones por registro, canal y mes de un año | función `cpat.f_transacciones` |

`/health` (proceso vivo) y `/ready` (la base responde) son para los probes y no están en la spec.

## Levantarla en local

```bash
just dev              # todo el monorepo; la API pública queda en http://localhost:8001 (docs en /docs)
just public-api-up    # solo la API pública (y Redis)
```

Necesita las variables `PUBLIC_API_DB_*` en el `.env` de la raíz (ver `.env.example`) con las credenciales del
rol de solo lectura: ver [Base de datos](#base-de-datos).

## Comandos

| Comando | Qué hace |
|---|---|
| `just public-api-test` | Unitarios y de contrato (schemathesis + snapshot de la spec), sin base |
| `just public-api-test-integration` | Integración contra un Postgres desechable que se levanta y se baja solo (incluye los permisos del rol) |
| `just public-api-drift` | Deriva: compara lo que espera el código con la base local real, con el rol de la API y en solo lectura |
| `just public-api-typecheck` | mypy en modo strict |
| `just public-api-openapi` | Regenera `openapi/openapi.json` (con `--check` solo verifica) |
| `just public-api-spectral` | Lint de la spec: OWASP y las reglas de `docs/convenciones.md` |
| `just public-api-audit` | Vulnerabilidades conocidas en las dependencias (`uv.lock`) |

`just install-dev` y `just test-coverage` incluyen la API pública: es lo que corre el CI compartido (unitarios,
schemathesis y el snapshot de la spec). Lo demás no corre en el CI: antes de abrir un PR, corre
`just public-api-typecheck`, `just public-api-test-integration` y `just public-api-spectral`.

## Capas y estructura

```
src/public_api/
  main.py          create_app(): middlewares, routers, OpenAPI y telemetría
  openapi.py       lo que FastAPI no genera solo en la spec (licencia, headers, 304, errores)
  core/            config, errores RFC 9457, middlewares, rate limit, logs, telemetría
  api/             HTTP: rutas, parámetros, status y headers. Llama al service
  services/        reglas de negocio, cursor y caché condicional
  repositories/    SQL con SQLAlchemy Core y bind params; devuelve filas
  db/              conexión y tables.py, el único lugar que conoce tablas y columnas
  schemas/         el contrato público con Pydantic (modelos de query y de respuesta)
```

Una petición recorre `api → services → repositories → db`, y la respuesta vuelve como un modelo de `schemas/`.
`tests/unit/test_capas.py` verifica qué capa puede importar a cuál. Los services lanzan los errores de
`core/errors.py`, no `HTTPException`.

## Contrato y decisiones de modelado

### Preguntas y respuestas

Solo las preguntas con `llave_api` (la `llave_api` es el nombre del campo en `/registros`), ordenadas por el
orden del formulario, con sus alternativas en la misma respuesta. Sin paginación. `permite_busqueda: "Sí"`
quiere decir que esa `llave_api` es un filtro de `/registros`.

`tipo_registro` dice qué tipos de registro ven la pregunta. Sale de `preguntas.aplicacion` con la misma regla que
el formulario del backend (sin distinguir mayúsculas ni espacios):

| `aplicacion` | `tipo_registro` |
|---|---|
| `solo_pa` | `Procedimiento administrativo de función común`, `Procedimiento administrativo de función específica` |
| `solo_tramite` | `Procedimiento administrativo de función específica`, `Otra Tramitación` |
| `pa_tramite`, NULL o vacío | los 3 tipos |
| otro valor | `[]` |

El filtro `tipo_registro` recibe **un** tipo y deja las preguntas que ese tipo ve; el campo es una **lista**.

### Registros

- **Fuente:** la vista `cpat.v_registros`, consultada directamente. Solo registros con código y validados por la
  autoridad; la API repite ese filtro por si alguien regenera la vista sin él.
- **Campos:** las columnas de la vista menos `validado_autoridad`, con los valores tal como están en la base
  (para que calcen con los filtros). Las fechas salen en ISO 8601 con la zona de Chile.
- **Filtros:** 8 datos del registro (`id`, `codigo`, `nombre`, `tipo_id`, `tipo_descripcion`, `estado`, `vigencia`,
  `usa_notificador_estado`) y 11 respuestas del formulario, exactamente las de `busqueda_api = true`.
- **Equivalencias con transacciones:** ver la tabla de
  [docs/convenciones.md](docs/convenciones.md#mismos-nombres-entre-registros-y-transacciones).
- **Grupos** (`otras_fuentes_normativas` y `documentos_requeridos`): salen tal como vienen de la vista, una lista
  de elementos donde cada elemento es una lista de objetos de una sola llave:
  `[[{"tipo": "Decreto"}, {"nombre": "Decreto 680…"}, {"url": "https://…"}], …]`. **No se combinan en un
  objeto** porque dentro de un elemento la misma llave se repite (`institucion_proveedora`, `documento` y
  `dato_solicitado` vienen de preguntas distintas) y se perderían datos.
- **Columnas Sí/No** (`requiere_otras_fuentes`, `requiere_documentos`): `Sí`, `No` o null si no se respondió;
  null no equivale a `No`. Solo con `Sí` viene el detalle en su grupo, y puede venir `Sí` con el grupo en null.
- **Prerrequisito:** la base tiene que estar al menos en la migración **0165** (`b037539a2cf6`). Las migraciones
  son del backend; esta API no crea ninguna.

### Transacciones

- **Campos publicados:** `anio`, `institucion` (objeto con `codigo`, `nombre`, `nivel`, `ministerio` y
  `codigo_ministerio`), `estado` (del registro), `id`, `codigo`, `nombre`, `vigencia_canal`, `canal`, `meses` (12
  × `{mes, cantidad, sin_informacion}`), `total` y `estado_transaccion` (del reporte de la institución).
- `cpat.f_transacciones` devuelve 37 columnas; la API **no expone** `validado_autoridad`, `validado_ctd`,
  `tipo_institucion`, `detalle_tipo_institucion`, `grupo_ltd`, `sigla`, `region`, `tipologia_subdere`,
  `estado_transaccion_id`, `clasificacion_bid`, `afecta_ltd` ni `seguimiento_ltd`.
- **Siempre se filtra por `validado_autoridad = 'Sí'`**; el cliente no lo puede cambiar.
- `anio` es obligatorio (desde 2024 hasta el año actual). La función siempre calcula un año completo y la API la
  llama de una de tres formas:

  | Forma | Cuándo | Canales que salen |
  |---|---|---|
  | Nivel central | `tipo_institucion=Nivel central` | Los que tuvieron transacciones en el año |
  | Municipios | `tipo_institucion=Municipalidad` | Los que tuvieron transacciones en el año |
  | Una institución | `codigo_institucion`, `nombre_institucion`, o un registro por `id` o `codigo` | Los declarados vigentes en la pregunta 27 |

  Por eso un mismo registro puede mostrar canales distintos según cómo se consulte.
- `nombre`, `estado`, `canal` y `vigencia_canal` filtran el resultado; `nombre` no identifica un registro (hay
  miles de nombres repetidos).

## Base de datos

La API usa **credenciales propias** (`PUBLIC_API_DB_*`), nunca las del backend, con un rol de solo lectura y
permisos mínimos. Cada sesión es además de solo lectura y con `statement_timeout`. El rol **lo crea Infra** en cert
y production; el SQL, las variables y cómo crearlo en local están en
[docs/base_de_datos.md](docs/base_de_datos.md).

## IP real y límite de uso

- Límite por IP en Redis (compartido entre pods): 60 por minuto en `/cpat/v1` y 20 por minuto en
  `/transacciones`. **Redis es obligatorio** fuera de local/test: con memoria la API no arranca.
- La IP sale de `X-Forwarded-For` solo si viene de un proxy declarado en `FORWARDED_ALLOW_IPS`. Qué proxy declarar
  y por qué nunca `*`: [docs/topologia.md](docs/topologia.md).
- `X-Client-Id` es opcional e **identifica, no autentica**: sale en los logs, no da acceso ni cambia el límite.

## Caché

Cada respuesta trae `ETag` y `Last-Modified`, calculados con consultas baratas a la base (no con un hash de la
respuesta). Con `If-None-Match` o `If-Modified-Since` vigentes la respuesta es 304 sin ejecutar la consulta de
datos (4 a 30 ms frente a hasta 0,8 s). `Cache-Control`: 5 minutos en registros y transacciones, 24 horas en
preguntas-respuestas.

## Licencia y términos de uso

Datos bajo **CC BY 4.0**. Atribución sugerida: "Fuente: Catálogo de Procedimientos Administrativos y
Tramitaciones (CPAT), Gobierno de Chile". Términos completos: [docs/terminos.md](docs/terminos.md).

## Versionamiento y deprecación

- El paquete lo versiona release-please (componente `public-api`, tags `public-api-vX.Y.Z`).
- El contrato tiene su propia versión (`info.version`, `API_VERSION` en `core/config.py`).
- Los cambios compatibles van en `/cpat/v1`. Los incompatibles van en `/cpat/v2`: se crea `api/v2/router.py`, que
  incluye los routers que no cambian y los nuevos; la operación de v1 se marca `deprecated=True` y responde con
  `Deprecation` y `Sunset` hasta apagarla. Los endpoints nuevos van siempre en la versión más moderna.

### Escritura futura

v1 es solo GET. Si algún día hay endpoints de escritura, se protegen con OAuth2/JWT (`fastapi.security`,
`Depends` y scopes de mínimo privilegio). Exigir autenticación en un GET existente rompe el contrato y va en
`/v2`.

## Seguridad (OWASP Top 10:2025)

| Riesgo | Control |
|---|---|
| A01 Control de acceso | Solo GET; rol de BD propio con permisos mínimos y sesiones de solo lectura; filtro base `validado_autoridad = 'Sí'` que el cliente no puede cambiar; CORS solo GET y sin credenciales |
| A02 Configuración | Settings validados al arrancar; headers de seguridad y CSP; sin header `Server`; contenedor no root; documentación pública por decisión (`PUBLIC_API_DOCS_ENABLED`) y separada del Swagger del backend |
| A03 Cadena de suministro | `uv.lock` con `--frozen`; imagen y uv con versión fija; Trivy, pip-audit y gitleaks |
| A04 Criptografía | HTTPS exigido detrás de un proxy de confianza; HSTS |
| A05 Inyección | Bind params; listas blancas en el schema; `ILIKE` escapado; sin caracteres de control |
| A06 Diseño inseguro | Cursor con máximo 100 filas; rate limit por IP real en Redis; `statement_timeout` de 15 s y tope de 20 s por petición; caché condicional |
| A07 Autenticación | GET anónimos por decisión; `X-Client-Id` no da acceso; JWT obligatorio para la escritura futura |
| A08 Integridad | Spec versionada y validada (snapshot en el CI; Spectral antes de cada PR) |
| A09 Logs y alertas | Logs JSON con request y trace id; eventos 4xx/5xx; OpenTelemetry |
| A10 Condiciones excepcionales | Handlers centralizados; 500 genérico; 503 por base caída o timeout |

## Operación

- **Imagen:** `Dockerfile` multi-stage, usuario no root (UID 10001), dependencias con `uv sync --frozen`. Uvicorn
  lee `FORWARDED_ALLOW_IPS` y `WEB_CONCURRENCY` del entorno.
- **Probes:** liveness en `/health`, readiness en `/ready`.
- **Logs, trazas y métricas:** [docs/observabilidad.md](docs/observabilidad.md).
- **Variables:** todas las `PUBLIC_API_*`, con su valor por defecto, están en `.env.example`.
- **Datos personales:** antes de publicar, `uv run python scripts/buscar_datos_personales.py` busca RUT, correos y
  teléfonos en los textos de la vista (solo lectura, muestra ejemplos enmascarados).

## Prueba de carga

[`carga/k6_registros_transacciones.js`](carga/k6_registros_transacciones.js) se corre en cert después del
despliegue: 10 y luego 50 consumidores, 5 minutos cada uno, 70 % registros y 30 % transacciones.

```bash
k6 run -e BASE_URL=https://<host-de-cert> -e ANIO=2025 carga/k6_registros_transacciones.js
```

Criterios: registros p95 bajo 300 ms; transacciones p95 bajo 1 s; errores (5xx) bajo 1 % sin contar los 429.
Mientras corre, mirar en Grafana el p95 del backend y la CPU y las conexiones de RDS: si se salen ±20 % de su
línea base, detenerla.

## Colección Postman

[`postman/cpat-public-api.postman_collection.json`](postman/cpat-public-api.postman_collection.json) se genera
desde la spec con `uv run python scripts/export_postman.py`. Para usarla:

1. En Postman: **Import** → el archivo.
2. Con Postman web, instala y elige el **Browser Agent** (o el Desktop Agent) para llegar a `localhost`.
3. Corre primero **Registros → Listar**: guarda en las variables el `cursor`, el `etag` y los datos de la primera
   fila que usan las demás requests.
4. En el Runner, pon un delay de ~300 ms entre requests, por el límite de solicitudes.

## Riesgos conocidos

- **Regenerar la vista borra el permiso del rol:** `f_generar_llaves_v_registros()` hace `DROP VIEW` + `CREATE
  VIEW` y se pierde el `GRANT`; la API falla en registros hasta volver a darlo. Arreglo de fondo: que la función
  dé el `GRANT` al final, o `ALTER DEFAULT PRIVILEGES`, en una migración del backend.
- **La API depende de la estructura de la vista:** si se regenera con otras columnas, cambia el contrato.
  `just public-api-drift` lo detecta antes de desplegar.
- **Consultas costosas:** el total con filtros sobre respuestas del formulario tarda ~1,5 s; cada página de
  transacciones recalcula el año completo (~0,5 s, en frío hasta 2,9 s). Dentro del `statement_timeout` y del
  tope de 20 s.
- **El rol lee tablas internas por `f_transacciones`** (`SECURITY INVOKER`), incluida `cpat.respuestas`. A futuro,
  un wrapper `SECURITY DEFINER` para dar solo `EXECUTE`.
- **IP real:** el límite por IP solo es correcto si `FORWARDED_ALLOW_IPS` declara exactamente el proxy que se
  conecta al pod.
- **Datos personales en textos libres** (`descripcion`, `acto_inicio`…): el script de búsqueda encontró correos,
  teléfonos y un RUT en cpat_devel; publicar queda pendiente de decidir si se enmascaran o se excluyen.
- **cert y production todavía no están en la 0165:** la API no funciona allá hasta que se migren.
- **Una pregunta nueva con `llave_api`** agrega una columna a la vista, pero no a la API hasta agregarla a
  `db/tables.py` y al modelo (cambio minor).
- **Cambiar `busqueda_api` en la base no cambia los filtros:** `permite_busqueda` se publica en vivo y puede no
  calzar con los filtros de `/registros` hasta la versión siguiente. La deriva lo detecta.
- **Cambiar una `llave_api` renombra un campo público:** después de publicar la v1 eso va en `/v2`.
- **Llaves repetidas en `documentos_requeridos`:** por eso los grupos salen sin combinar.
