# CPAT API pública

API de **solo lectura** y **sin autenticación** del Catálogo de Procedimientos Administrativos y Tramitaciones
(CPAT). Publica las instituciones del catálogo, sus registros, sus transacciones por canal y mes, y las preguntas
del formulario que explican cada campo. Es un servicio independiente del backend (FastAPI, Python 3.13) y no
importa nada de `backend/`.

- Documentación interactiva: `/docs` (Swagger UI) y `/redoc`. Spec: `/openapi.json`, versionada en
  [`openapi/openapi.json`](openapi/openapi.json).
- **El estándar de la API** (nombres, paginación, orden, filtros, envoltorio, errores, caché, headers, límites y
  versionado) está en [docs/convenciones.md](docs/convenciones.md). Este README no lo repite.

## Endpoints

| Endpoint | Qué entrega | Fuente |
|---|---|---|
| `GET /api/v1/instituciones` | Las instituciones validadas por la autoridad, con filtros | `cpat.instituciones`, `cpat.periodos_instituciones` |
| `GET /api/v1/instituciones/{id_institucion}` | Una institución por su `id` | `cpat.instituciones`, `cpat.periodos_instituciones` |
| `GET /api/v1/preguntas-respuestas` | Preguntas del formulario con sus alternativas | `cpat.preguntas`, `cpat.alternativas` |
| `GET /api/v1/registros/{registro_id}` | Un registro por su `id` | vista `cpat.v_registros` |
| `GET /api/v1/instituciones/codigo/{codigo_institucion}/registros` | Los registros de una institución, por su código, con filtros por registro y respuestas | vista `cpat.v_registros` |
| `GET /api/v1/instituciones/id/{id_institucion}/registros` | Los registros de una institución, por su id, con filtros por registro y respuestas | vista `cpat.v_registros` |
| `GET /api/v1/instituciones/codigo/{codigo_institucion}/transacciones` | Las transacciones de una institución, por su código: por registro, canal y mes de un año | función `cpat.f_transacciones_api` |
| `GET /api/v1/instituciones/id/{id_institucion}/transacciones` | Las transacciones de una institución, por su id: por registro, canal y mes de un año | función `cpat.f_transacciones_api` |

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

Las preguntas que publica la API (las que tienen `llave_api` en la base; la `llave_api` no se publica), ordenadas
por el orden del formulario, con sus alternativas en la misma respuesta. Sin paginación. Es el catálogo de los
`id_pregunta` e `id_alternativa` que aparecen en `nomina` y que usan los filtros de registros.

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

- **Fuente:** la vista `cpat.v_registros` (migraciones 0166 y 0168), consultada directamente. La vista ya trae
  solo los registros publicables (con código y validados por la autoridad).
- **Sin listado de todos los registros:** se piden por institución (por código o por id) o de a uno por su `id`.
  `GET /api/v1/registros` se eliminó porque recorría el catálogo completo (~58 mil registros con su `nomina`).
- **Campos:** las 11 columnas de la vista, en su orden: `id`, `codigo`, `tipo_procedimiento` (`{id,
  descripcion}`), `id_codificador`, `institucion` (`{id, codigo, nombre, nivel, codigo_ministerio, ministerio}`),
  `nomina`, `fecha_creacion`, `fecha_actualizacion`, `vigencia` (`vigente` o `no_vigente`), `fecha_fin_vigencia` y
  `estado`. Las fechas salen en ISO 8601 con la zona de Chile, tal como las arma la vista.
- **`nomina`:** las respuestas del formulario agrupadas: `caracterizacion` (una lista de respuestas) y
  `notificaciones`, `interop` y `marco_normativo` (null, o una lista de bloques `{respuestas}`). Cada respuesta es
  `{id_pregunta, pregunta, alternativas: [{id_alternativa, alternativa}]}`; en las preguntas de texto
  `id_alternativa` es null y `alternativa` trae lo escrito. Las preguntas 16 y 17 (moneda y monto) no se publican.
- **Filtros de las rutas por institución:** del registro (`id`, `codigo`, `tipo_id`) y de sus respuestas de
  caracterización (`id_pregunta`, `id_alternativa`, con los ids de `/preguntas-respuestas`). `id_pregunta` acepta
  solo las 27 preguntas con alternativas; una pregunta sin respuestas sigue siendo filtro y da `data: []`. Sin
  `id_pregunta`, `id_alternativa` busca en todas esas preguntas. No hay búsqueda por texto. La institución va en
  la ruta: `id_institucion`, `codigo_institucion` o `nivel_institucion` como query responden 422.
- **Orden:** `sort` por `codigo` (por defecto), `id`, `nombre_institucion`, `fecha_creacion` o
  `fecha_actualizacion`; con `-` delante es descendente. Los null van al final y el desempate es `id`.
- **Por qué los filtros de respuestas leen `cpat.respuestas`:** filtrar el json de `nomina` tarda ~10 veces más.
- **Rutas de institución:** son `/instituciones/codigo/{codigo_institucion}/registros` e
  `/instituciones/id/{id_institucion}/registros`. Sin los segmentos `codigo` e `id` las dos serían
  `/instituciones/{…}/registros`, rutas equivalentes (FastAPI tomaría siempre la primera y Spectral las rechaza).
- **Equivalencias con transacciones:** ver la tabla de
  [docs/convenciones.md](docs/convenciones.md#mismos-nombres-entre-registros-y-transacciones).
- **Prerrequisito:** la base tiene que estar al menos en la migración **0173** (`875b93dd9f70`). Las migraciones
  son del backend; esta API no crea ninguna.

### Transacciones

- **Fuente:** `cpat.f_transacciones_api` (migraciones 0169, 0170 y 0173). Desde la 0173 no llama a
  `cpat.f_transacciones`: deja los mismos registros que `cpat.v_registros` (con código y validados por la
  autoridad, vigentes o no) y, por cada uno, los canales declarados (`vigencia_canal` `vigente`) y los que tienen
  transacciones en el año sin estar declarados (`no_vigente`).
- **Campos:** los de la función, en su orden: `institucion` (igual que en registros), `id`, `codigo`, `nombre`,
  `canal` (`digital`, `presencial` o `telefonico`), `vigencia_canal` (`vigente` o `no_vigente`), `meses` (12 ×
  `{mes, cantidad}`), `total`, `vigencia` (del registro, `vigente` o `no_vigente`, como en registros) y `estado`
  (del registro). Una fila por registro y canal (clave `id` + `canal`). `cantidad` y `total` son null si no hay
  datos o si se declaró sin información. `meta.anio` repite el año pedido.
- **Siempre por institución, en la ruta:** como en registros,
  `/instituciones/codigo/{codigo_institucion}/transacciones` o `/instituciones/id/{id_institucion}/transacciones`;
  `anio` (desde 2024 hasta el año actual) es obligatorio. `id_institucion` o `codigo_institucion` como query
  responden 422, y `/api/v1/transacciones` ya no existe (404). Tampoco hay consulta por nivel (`nivel_institucion`
  responde 422): recorría todas las instituciones de nivel central o todas las municipalidades.
- `id` o `codigo` dejan un registro de esa institución; si no es suyo, no hay filas. Una institución que no existe
  responde 200 con `data: []`.
- `canal` y `vigencia_canal` filtran el resultado.

### Instituciones

- **Cuáles:** las validadas por la autoridad (algún período en `cpat.periodos_instituciones` con estado 4), la misma
  condición con que `cpat.v_registros` y `cpat.f_transacciones_api` dejan los registros. Así cada institución del
  listado es un `id_institucion` (o `codigo_institucion`) válido para las rutas de registros y transacciones. En
  `cpat_local` son 590 de 988 (863 vigentes). Las no validadas no salen: su detalle responde 404.
- **Fuente:** `cpat.instituciones`, consultada directamente (sin vista ni migración). El rol ya la lee completa.
- **Campos** (iguales en el listado y en el detalle): `id`, `codigo`, `nombre`, `sigla`, `nivel`
  (`municipalidad` o `nivel_central`), `codigo_ministerio`, `ministerio` y `vigencia` (`vigente` o `no_vigente`, de
  `instituciones.vigente`). `nivel` y el ministerio se calculan como en la 0166: una institución sale igual aquí y
  en `institucion` de los registros (`just public-api-drift` lo compara). `sigla` es null cuando la base guarda `""`.
- **No se publican** las clasificaciones internas (`grupo_ltd`, `afecta_ltd`, `clasificacion_*`, `dr`,
  `tipologia_subdere`…) ni `region`, que ninguna migración crea.
- **Filtros:** `codigo`, `nivel`, `vigencia` y `codigo_ministerio`, por igualdad exacta. No hay búsqueda por texto.
- **Orden:** `sort` por `codigo` (por defecto), `id` o `nombre`; con `-` delante es descendente. El desempate es `id`.
- **Detalle:** `/instituciones/{id_institucion}`, solo por id; para buscar por código, `?codigo=` en el listado. No
  choca con `/instituciones/id/{id_institucion}/…`: tienen distinto número de segmentos. Por eso
  `/instituciones/transacciones` o `/instituciones/X` responden 422 (id inválido) y no 404.

## Base de datos

La API usa **credenciales propias** (`PUBLIC_API_DB_*`), nunca las del backend, con un rol de solo lectura y
permisos mínimos. Cada sesión es además de solo lectura y con `statement_timeout`. El rol **lo crea Infra** en cert
y production; el SQL, las variables y cómo crearlo en local están en
[docs/base_de_datos.md](docs/base_de_datos.md).

## IP real y límite de uso

- Límite por IP en Redis (compartido entre pods): 60 por minuto en `/api/v1` y 20 por minuto en las
  transacciones (las dos rutas suman al mismo contador). **Redis es obligatorio** fuera de local/test: con memoria
  la API no arranca.
- La IP sale de `X-Forwarded-For` solo si viene de un proxy declarado en `FORWARDED_ALLOW_IPS`. Qué proxy declarar
  y por qué nunca `*`: [docs/topologia.md](docs/topologia.md).
- `X-Client-Id` es opcional e **identifica, no autentica**: sale en los logs, no da acceso ni cambia el límite.

## Caché

Cada respuesta trae `ETag` y `Last-Modified`, calculados con consultas baratas a la base (no con un hash de la
respuesta). Con `If-None-Match` o `If-Modified-Since` vigentes la respuesta es 304 sin ejecutar la consulta de
datos (4 a 30 ms frente a hasta 0,8 s). `Cache-Control`: 5 minutos en instituciones, registros y transacciones, 24
horas en preguntas-respuestas.

En registros, el ETag incluye una huella de los textos de preguntas y alternativas que trae `nomina`, y solo
`If-None-Match` da 304: dejar de publicar un registro o corregir un texto no mueve ninguna fecha, así que
`If-Modified-Since` respondería 304 con datos viejos. En instituciones pasa lo mismo: el ETag es una huella de lo
publicado, porque una institución que queda validada no mueve ninguna fecha.

## Licencia y términos de uso

- **Código:** licencia **Apache 2.0**. Ver [LICENSE](LICENSE) y [NOTICE](NOTICE).
- **Datos:** **CC BY 4.0**. Atribución sugerida: "Fuente: Catálogo de Procedimientos Administrativos y
  Tramitaciones (CPAT), Gobierno de Chile". Términos completos: [docs/terminos.md](docs/terminos.md).

## Versionamiento y deprecación

- El paquete no está en release-please: su versión (`version` en `pyproject.toml`) no sube sola y no hay tags
  `public-api-vX.Y.Z`.
- El contrato tiene su propia versión (`info.version`, `API_VERSION` en `core/config.py`).
- Los cambios compatibles van en `/api/v1`. Los incompatibles van en `/api/v2`: se crea `api/v2/router.py`, que
  incluye los routers que no cambian y los nuevos; la operación de v1 se marca `deprecated=True` y responde con
  `Deprecation` y `Sunset` hasta apagarla. Los endpoints nuevos van siempre en la versión más moderna.

### Escritura futura

v1 es solo GET. Si algún día hay endpoints de escritura, se protegen con OAuth2/JWT (`fastapi.security`,
`Depends` y scopes de mínimo privilegio). Exigir autenticación en un GET existente rompe el contrato y va en
`/v2`.

## Seguridad (OWASP Top 10:2025)

| Riesgo | Control |
|---|---|
| A01 Control de acceso | Solo GET; rol de BD propio con permisos mínimos y sesiones de solo lectura; la vista y la función solo traen lo publicable (validado por la autoridad) y el cliente no lo puede cambiar; CORS solo GET y sin credenciales |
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
- **Conexiones y apagado:** uvicorn mantiene las conexiones inactivas 65 s, más que el idle timeout del ALB (60 s),
  para que no aparezcan 502. Al recibir SIGTERM espera hasta 25 s a las solicitudes en curso.
- **Logs, trazas y métricas:** [docs/observabilidad.md](docs/observabilidad.md).
- **Variables:** todas las `PUBLIC_API_*`, con su valor por defecto, están en `.env.example`.
- **Datos personales:** antes de publicar, `uv run python scripts/buscar_datos_personales.py` busca RUT, correos y
  teléfonos en los textos de la vista (solo lectura, muestra ejemplos enmascarados). La API los enmascara al
  responder con los mismos patrones.

## Prueba de carga

[`carga/k6_registros_transacciones.js`](carga/k6_registros_transacciones.js) se corre en cert después del
despliegue: 10 y luego 50 consumidores, 5 minutos cada uno, 70 % registros y 30 % transacciones, de las
instituciones de `INSTITUCIONES`.

```bash
k6 run -e BASE_URL=https://<host-de-cert> -e ANIO=2025 -e INSTITUCIONES=<código>,<código> \
    carga/k6_registros_transacciones.js
```

Criterios: registros p95 bajo 300 ms; transacciones p95 bajo 1 s; errores (5xx) bajo 1 % sin contar los 429.
Mientras corre, mirar en Grafana el p95 del backend y la CPU y las conexiones de RDS: si se salen ±20 % de su
línea base, detenerla.

## Colección Postman

[`postman/cpat-public-api.postman_collection.json`](postman/cpat-public-api.postman_collection.json) se genera
desde la spec con `uv run python scripts/export_postman.py`. Para usarla:

1. En Postman: **Import** → el archivo.
2. Con Postman web, instala y elige el **Browser Agent** (o el Desktop Agent) para llegar a `localhost`.
3. Corre primero **Registros → Por institución (id)** (la institución está en la variable `id_institucion`):
   guarda en las variables el `cursor`, el `etag` y los datos de la primera fila que usan las demás requests.
4. En el Runner, pon un delay de ~300 ms entre requests, por el límite de solicitudes.

## Riesgos conocidos

- **Recrear la vista o la función borra el permiso del rol:** una migración con `DROP VIEW` + `CREATE VIEW` (como
  la 0166) o `DROP FUNCTION` (como la 0170) se lleva el `GRANT`; la API falla hasta volver a darlo (ver
  [docs/base_de_datos.md](docs/base_de_datos.md)). Arreglo de fondo: que esas migraciones den el `GRANT` al
  final, o `ALTER DEFAULT PRIVILEGES`.
- **La API depende de la estructura de la vista:** si se regenera con otras columnas, cambia el contrato.
  `just public-api-drift` lo detecta antes de desplegar.
- **Consultas costosas:** cada página de transacciones recalcula el año completo de la institución (en local, ~15
  ms para una de 270 filas). Dentro del `statement_timeout` y del tope de 20 s.
- **El rol lee tablas internas por `f_transacciones_api`** (`SECURITY INVOKER`), incluida `cpat.respuestas`. A
  futuro, un wrapper `SECURITY DEFINER` para dar solo `EXECUTE`.
- **IP real:** el límite por IP solo es correcto si `FORWARDED_ALLOW_IPS` declara exactamente el proxy que se
  conecta al pod.
- **Datos personales en textos libres** (las respuestas de texto de `nomina`, como la descripción): la API
  enmascara con `*` los RUT, correos y teléfonos al responder (`services/datos_personales.py`); la vista los sigue
  teniendo. Lo que no calce con los patrones (por ejemplo, un nombre) sale tal cual, y algunos números de normas
  pueden quedar enmascarados por parecer teléfonos.
- **cert y production todavía no están en la 0173:** la API no funciona allá hasta que se migren.
- **Una pregunta nueva de caracterización con alternativas** sale en `nomina`, pero no es filtro hasta agregarla a
  `PREGUNTAS_FILTRABLES` (cambio minor). La deriva lo detecta.
