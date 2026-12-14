# Convenciones de la API pública

Este es el estándar de la API: cómo se nombran las cosas, cómo se pagina, cómo se ordena y filtra, cómo son las
respuestas y los errores. Vale para los recursos actuales y para los que se agreguen. La spec versionada
(`openapi/openapi.json`) es la fuente de verdad de cada campo; este documento explica las reglas detrás.

## Nombres

- **El dominio va en español y la estructura en inglés.** Rutas, campos y filtros en español
  (`/api/v1/preguntas-respuestas`, `codigo`, `institucion.nombre`). Paginación, envoltorio y errores en inglés:
  `limit`, `cursor`, `sort`, `data`, `meta`, `links`, y los campos de RFC 9457.
- **Rutas en kebab-case y en plural** (`/preguntas-respuestas`, `/registros`); los recursos anidados siguen el
  mismo patrón (`/instituciones/codigo/{codigo_institucion}/transacciones`). Las rutas nombran recursos, nunca
  acciones. Si un recurso se busca por dos claves, cada una va con su propio segmento para que las rutas no sean
  equivalentes (`/instituciones/codigo/{codigo_institucion}/registros`, `/instituciones/id/{id_institucion}/registros`).
  El detalle de una institución, `/instituciones/{id_institucion}`, se pide solo por id y no lleva segmento: no
  choca con esas rutas porque tiene otro número de segmentos.
- **Campos y parámetros en snake_case** (`fecha_actualizacion`, `codigo_institucion`).
- **Los valores que se filtran también van en snake_case y sin tildes:** `nivel` (`municipalidad`,
  `nivel_central`), `vigencia` y `vigencia_canal` (`vigente`, `no_vigente`), `canal` (`digital`, `presencial`,
  `telefonico`).
- Spectral (`just public-api-spectral`) revisa estas reglas sobre la spec.

### Mismos nombres entre registros y transacciones

Un mismo dato se llama igual en los dos recursos; la vista y la función ya usan esos nombres:

| En la API | En registros (`v_registros`) | En transacciones (`f_transacciones_api`) |
|---|---|---|
| `id` | `id` | `id` |
| `codigo` | `codigo` | `codigo` |
| `nombre` | en `nomina` (pregunta 2) | `nombre` |
| `estado` | `estado` | `estado` |
| `vigencia` | `vigencia` | `vigencia` |
| `institucion` (`id`, `codigo`, `nombre`, `nivel`, `codigo_ministerio`, `ministerio`) | `institucion` | `institucion` |

`/instituciones` usa esos mismos nombres y valores para `id`, `codigo`, `nombre`, `nivel`, `codigo_ministerio` y
`ministerio`, y agrega `sigla` y `vigencia`.

La institución también se llama igual en los dos y va en la ruta: `/instituciones/codigo/{codigo_institucion}/…`
e `/instituciones/id/{id_institucion}/…`; como query responden 422. Los argumentos de la función no son
parámetros: `?id_registro=` responde 422.

## Prefijo y versionado

- Las rutas de datos cuelgan de `/api/v1`. `/health` y `/ready` quedan fuera del prefijo y de la spec; `/docs`,
  `/redoc` y `/openapi.json` quedan en la raíz.
- **Cambios compatibles van en la versión vigente:** agregar un campo, un filtro opcional o un endpoint. Los
  clientes deben ignorar campos que no conocen.
- **Cambios incompatibles van en `/v2`:** quitar o renombrar un campo o filtro, cambiar un tipo, exigir
  autenticación en un GET existente. Revisa el diff de `openapi/openapi.json` en el PR para detectarlos.
- **Deprecación:** la operación vieja se marca `deprecated: true` en la spec y responde con los headers
  `Deprecation` y `Sunset` (fecha de apagado). Conviven las dos versiones hasta esa fecha.
- `info.version` de la spec (`API_VERSION`, hoy `1.0.0`) es la versión del contrato, independiente de la versión
  del paquete (`version` en `pyproject.toml`).

## Envoltorio de respuesta

**Colección con cursor** (`/instituciones`, `/instituciones/codigo/{codigo_institucion}/registros`,
`/instituciones/id/{id_institucion}/registros` y sus equivalentes `…/transacciones`; en transacciones `meta` trae
además `anio`):

```json
{
  "data": [ ... ],
  "meta": {"limit": 100, "count": 100, "total": 146, "next_cursor": "eyJ..."},
  "links": {
    "self": "/api/v1/instituciones/id/441/registros?limit=100",
    "next": "/api/v1/instituciones/id/441/registros?limit=100&cursor=eyJ..."
  }
}
```

- `count`: filas de esta respuesta. `limit`: las pedidas.
- `total`: **solo en la primera página** (la que no trae `cursor`); en las siguientes es `null`. Contar con
  filtros sobre respuestas del formulario cuesta ~1,5 s, y no se paga en cada página.
- `next_cursor` y `links.next`: `null` en la última página.
- `links` son relativos (ruta + query); `links.next` es la misma query con el cursor nuevo.

**Colección sin paginación** (hoy solo `/preguntas-respuestas`): `{"data": [...], "meta": {"total": N}}`, sin
`links`; `total` es el largo de `data`. `limit` y `cursor` responden 422.

**Un ítem** (`/registros/{registro_id}` e `/instituciones/{id_institucion}`): `{"data": {...}}`.

## Paginación por cursor

- No hay páginas numeradas: no existen `page`, `total_pages` ni `OFFSET`. `?page=` responde 422.
- `limit`: de 1 a 100 (por defecto 100). `cursor`: el texto opaco de `meta.next_cursor`, tal cual.
- El cursor guarda dónde quedó la última fila, el `sort` y los filtros. Sirve solo con la misma consulta: si
  cambias un filtro o el orden, empieza de nuevo sin cursor. Un cursor alterado o de otra consulta responde 400
  con `errors[0].parameter = "cursor"`.
- Por qué cursor y no páginas: una página profunda con `OFFSET` tardaba 1 s; con cursor cualquier posición cuesta
  lo mismo, y si los datos cambian entre una página y la siguiente no se repiten ni se saltan filas.

## Orden

- `sort=campo` (ascendente) o `sort=-campo` (descendente), **un solo campo**. Los valores permitidos están en el
  patrón del parámetro en la spec. Los null van al final.
- Siempre se agrega un desempate estable: `id` en registros e instituciones; `id` y `canal` en transacciones.

## Filtros

- Todos opcionales; si vienen varios, se combinan con AND.
- **Los de texto comparan por igualdad exacta, sin distinguir mayúsculas ni espacios en los extremos.** No hay
  búsqueda parcial, salvo `q` en `/preguntas-respuestas` (contiene; `%` y `_` se buscan tal cual).
- **Las respuestas del formulario se filtran por id** (`id_pregunta`, `id_alternativa`), con los valores de
  `/preguntas-respuestas`, nunca por texto.
- Un filtro que no encuentra nada responde 200 con `data: []`, no 404.
- Un parámetro desconocido responde 422. Los textos tienen un máximo de 255 caracteres y no admiten caracteres
  de control.
- Las fechas de entrada son `AAAA-MM-DD`.

## Fechas

Las fechas de salida van en ISO 8601 con el offset de Chile (`2025-03-14T10:22:00-03:00`).

## Errores (RFC 9457)

Todos los errores son `application/problem+json`, con el formato de Problem Details (RFC 9457, el estándar de
errores HTTP en JSON):

```json
{
  "type": "urn:cpat:public-api:problem:not-found",
  "title": "Recurso no encontrado",
  "status": 404,
  "detail": "Registro no encontrado",
  "instance": "/api/v1/registros/999",
  "code": "not_found",
  "request_id": "0f8c2b7e5a4d4c1b9e6f3a2d1c0b9a8e",
  "errors": null
}
```

- `status` es igual al HTTP. `instance` es la ruta, sin query. `code` es estable: programa contra él, no contra
  `title` ni `detail`.
- `errors`: en 400 y 422, la lista `[{"parameter", "message"}]`; `null` en el resto.
- Nunca incluyen el valor que mandaste, trazas, SQL ni mensajes de la base.
- Manda `request_id` cuando reportes un problema: con él se encuentra la petición en los logs.

| Status | `code` | `type` | Cuándo |
|---|---|---|---|
| 400 | `bad_request` | `urn:cpat:public-api:problem:bad-request` | Regla que no cabe en el schema: falta el tipo o la institución, año sin datos, cursor inválido, HTTP sin TLS |
| 404 | `not_found` | `urn:cpat:public-api:problem:not-found` | El recurso o la ruta no existen |
| 405 | `method_not_allowed` | `urn:cpat:public-api:problem:method-not-allowed` | Un método distinto de GET (incluido HEAD), con `Allow: GET` |
| 422 | `validation_error` | `urn:cpat:public-api:problem:validation-error` | Tipo, formato o rango inválido, o un parámetro desconocido |
| 429 | `rate_limited` | `urn:cpat:public-api:problem:rate-limited` | Se superó el límite de solicitudes, con `Retry-After` |
| 500 | `internal_error` | `urn:cpat:public-api:problem:internal-error` | Error no controlado |
| 503 | `service_unavailable` | `urn:cpat:public-api:problem:service-unavailable` | Base no disponible o consulta demasiado larga, con `Retry-After: 30` |
| 503 | `request_timeout` | `urn:cpat:public-api:problem:request-timeout` | La petición superó el tope de 20 s, con `Retry-After: 30` |

## Caché

- `Cache-Control: public, max-age=300` en instituciones, registros y transacciones; `max-age=86400` en
  preguntas-respuestas, que casi no cambia. Los errores van con `no-store`.
- **Caché condicional:** cada respuesta trae `ETag` (débil, `W/"…"`) y `Last-Modified`. Reenvíalos en
  `If-None-Match` o `If-Modified-Since`: si los datos no cambiaron, la respuesta es **304** sin cuerpo y no se
  ejecuta la consulta. `If-None-Match` manda sobre `If-Modified-Since`. En registros e instituciones solo
  `If-None-Match` da 304: un registro que deja de publicarse, un texto del formulario corregido o una institución
  que queda validada no cambian `Last-Modified`, así que `If-Modified-Since` responde siempre 200.

## Límite de solicitudes

- Por IP: 60 por minuto en todo `/api/v1`, y además 20 por minuto en las transacciones (la consulta más cara; las
  dos rutas suman al mismo contador).
- Todas las respuestas de `/api/v1` traen `RateLimit-Limit`, `RateLimit-Remaining` y `RateLimit-Reset`
  (segundos hasta que se libera cupo). Al pasarse: 429 con `Retry-After`.

## Tope por petición

Ninguna petición dura más de 20 s: si se pasa, responde 503 `request_timeout`. Cada consulta a la base tiene
además un tope de 15 s (503 `service_unavailable`).

## Headers

| Header | Dirección | Qué es |
|---|---|---|
| `X-Request-ID` | ida y vuelta | Si lo mandas (8 a 128 caracteres: letras, números, `.`, `_`, `-`) se usa ese; si no, se genera. Va en todas las respuestas y en `request_id` de los errores |
| `X-Client-Id` | ida | **Opcional.** Identifica a tu aplicación en los logs y métricas, para poder ayudarte. **No es autenticación:** no da acceso ni cambia el límite. Formato: 3 a 64 caracteres (letras sin tilde, números, `.`, `_`, `-`); con otro formato no da error, se registra como `invalid` |
| `ETag`, `Last-Modified`, `Cache-Control` | vuelta | Caché (ver arriba) |
| `RateLimit-*`, `Retry-After` | vuelta | Límite de solicitudes |
| `If-None-Match`, `If-Modified-Since` | ida | Revalidación (304) |

Además, todas las respuestas llevan headers de seguridad (`X-Content-Type-Options`, `X-Frame-Options`,
`Referrer-Policy`, HSTS y una CSP estricta) y no llevan `Server`.

## Licencia

Los datos se publican bajo **CC BY 4.0**, declarada en `info.license` de la spec. Atribución sugerida: "Fuente:
Catálogo de Procedimientos Administrativos y Tramitaciones (CPAT), Gobierno de Chile". Ver
[terminos.md](terminos.md).

El código de la API es otra cosa: va bajo **Apache 2.0** ([LICENSE](../LICENSE) y [NOTICE](../NOTICE)).
`info.license` de la spec se refiere a los datos, no al código.

## La spec versionada

1. La spec se genera desde el código (FastAPI + `src/public_api/openapi.py`) y se guarda en
   `openapi/openapi.json`. Se regenera con `just public-api-openapi`.
2. Un test de snapshot (corre en el CI) falla si el archivo no está al día: todo cambio de contrato se ve en el diff del PR.
3. Antes del PR, `just public-api-spectral` revisa la spec con OWASP y las reglas de este documento.
4. schemathesis prueba que la API responde lo que dice la spec.
5. `/openapi.json` sirve exactamente ese archivo; Backstage lo lee desde el repo.
