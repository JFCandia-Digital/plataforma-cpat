# Convenciones de la API pública

Este es el estándar de la API: cómo se nombran las cosas, cómo se pagina, cómo se ordena y filtra, cómo son las
respuestas y los errores. Vale para los recursos actuales y para los que se agreguen. La spec versionada
(`openapi/openapi.json`) es la fuente de verdad de cada campo; este documento explica las reglas detrás.

## Nombres

- **El dominio va en español y la estructura en inglés.** Rutas, campos y filtros en español (`/cpat/v1/registros`,
  `codigo`, `institucion.nombre`). Paginación, envoltorio y errores en inglés: `limit`, `cursor`, `sort`, `data`,
  `meta`, `links`, y los campos de RFC 9457.
- **Rutas en kebab-case y en plural** (`/preguntas-respuestas`, `/transacciones`); los recursos anidados siguen el
  mismo patrón (`/instituciones/{codigo_institucion}/registros`). Las rutas nombran recursos, nunca acciones.
- **Campos y parámetros en snake_case** (`fecha_actualizacion`, `codigo_institucion`).
- Spectral (`just public-api-spectral`) revisa estas reglas sobre la spec.

### Mismos nombres entre registros y transacciones

Un mismo dato se llama igual en los dos recursos, aunque en la base tenga otro nombre:

| En la API | En `/registros` (vista) | En `/transacciones` (`f_transacciones`) |
|---|---|---|
| `id` | `id` | `id_registro` |
| `codigo` | `codigo` | `codigo_registro` |
| `nombre` | `nombre` | `nombre_registro` |
| `estado` | `estado` | `estado_registro` |
| `institucion.codigo` | `institucion ->> 'codigo'` | `codigo_institucion` |
| `institucion.nombre` | `institucion ->> 'nombre'` | `nombre_institucion` |
| `institucion.nivel` | `institucion ->> 'nivel'` | `nivel_institucion` |
| `institucion.ministerio` / `codigo_ministerio` | mismas llaves | `ministerio` / `codigo_ministerio` |

Los nombres originales de la función no son parámetros: `?id_registro=` responde 422.

### Las `llave_api` son contrato

Los campos y filtros de respuestas del formulario en `/registros` se llaman como la `llave_api` de su pregunta
(`pago_asociado`, `nivel_digitalizacion`…). Una vez publicada la v1, **una `llave_api` no se cambia** sin una
nueva versión de la API: cambiarla y regenerar la vista renombra una columna pública. Tampoco se cambia
`busqueda_api` por fuera de una versión (agregar un filtro es minor; quitarlo es `deprecated` y luego `/v2`).
`just public-api-drift` detecta las dos cosas.

## Prefijo y versionado

- Las rutas de datos cuelgan de `/cpat/v1`. `/health` y `/ready` quedan fuera del prefijo y de la spec; `/docs`,
  `/redoc` y `/openapi.json` quedan en la raíz.
- **Cambios compatibles van en la versión vigente:** agregar un campo, un filtro opcional o un endpoint. Los
  clientes deben ignorar campos que no conocen.
- **Cambios incompatibles van en `/v2`:** quitar o renombrar un campo o filtro, cambiar un tipo, exigir
  autenticación en un GET existente. Revisa el diff de `openapi/openapi.json` en el PR para detectarlos.
- **Deprecación:** la operación vieja se marca `deprecated: true` en la spec y responde con los headers
  `Deprecation` y `Sunset` (fecha de apagado). Conviven las dos versiones hasta esa fecha.
- `info.version` de la spec (`API_VERSION`, hoy `1.0.0`) es la versión del contrato, independiente de la versión
  del paquete que maneja release-please.

## Envoltorio de respuesta

**Colección con cursor** (`/registros`, `/instituciones/{codigo_institucion}/registros`, `/transacciones`):

```json
{
  "data": [ ... ],
  "meta": {"limit": 100, "count": 100, "total": 58670, "next_cursor": "eyJ..."},
  "links": {"self": "/cpat/v1/registros?limit=100", "next": "/cpat/v1/registros?limit=100&cursor=eyJ..."}
}
```

- `count`: filas de esta respuesta. `limit`: las pedidas.
- `total`: **solo en la primera página** (la que no trae `cursor`); en las siguientes es `null`. Contar con
  filtros sobre respuestas del formulario cuesta ~1,5 s, y no se paga en cada página.
- `next_cursor` y `links.next`: `null` en la última página.
- `links` son relativos (ruta + query); `links.next` es la misma query con el cursor nuevo.

**Colección sin paginación** (hoy solo `/preguntas-respuestas`): `{"data": [...], "meta": {"total": N}}`, sin
`links`; `total` es el largo de `data`. `limit` y `cursor` responden 422.

**Un ítem** (`/registros/{registro_id}`): `{"data": {...}}`.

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
- Siempre se agrega un desempate estable: `id` en registros; `id` y `canal` en transacciones.

## Filtros

- Todos opcionales; si vienen varios, se combinan con AND.
- **Los de texto comparan por igualdad exacta, sin distinguir mayúsculas ni espacios en los extremos.** No hay
  búsqueda parcial, salvo `q` en `/preguntas-respuestas` (contiene; `%` y `_` se buscan tal cual).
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
  "instance": "/cpat/v1/registros/999",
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

- `Cache-Control: public, max-age=300` en registros y transacciones; `max-age=86400` en preguntas-respuestas,
  que casi no cambia. Los errores van con `no-store`.
- **Caché condicional:** cada respuesta trae `ETag` (débil, `W/"…"`) y `Last-Modified`. Reenvíalos en
  `If-None-Match` o `If-Modified-Since`: si los datos no cambiaron, la respuesta es **304** sin cuerpo y no se
  ejecuta la consulta. `If-None-Match` manda sobre `If-Modified-Since`.

## Límite de solicitudes

- Por IP: 60 por minuto en todo `/cpat/v1`, y además 20 por minuto en `/transacciones` (la consulta más cara).
- Todas las respuestas de `/cpat/v1` traen `RateLimit-Limit`, `RateLimit-Remaining` y `RateLimit-Reset`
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

## La spec versionada

1. La spec se genera desde el código (FastAPI + `src/public_api/openapi.py`) y se guarda en
   `openapi/openapi.json`. Se regenera con `just public-api-openapi`.
2. Un test de snapshot (corre en el CI) falla si el archivo no está al día: todo cambio de contrato se ve en el diff del PR.
3. Antes del PR, `just public-api-spectral` revisa la spec con OWASP y las reglas de este documento.
4. schemathesis prueba que la API responde lo que dice la spec.
5. `/openapi.json` sirve exactamente ese archivo; Backstage lo lee desde el repo.
