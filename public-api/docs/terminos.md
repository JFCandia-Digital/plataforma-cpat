# Términos de uso de la API pública del CPAT

## Licencia

Los datos que entrega esta API se publican bajo la licencia
[Creative Commons Atribución 4.0 Internacional (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/deed.es).
Puedes copiarlos, redistribuirlos, transformarlos y usarlos para cualquier fin, incluso comercial, siempre que
des el crédito correspondiente.

**Atribución sugerida:**

> Fuente: Catálogo de Procedimientos Administrativos y Tramitaciones (CPAT), Gobierno de Chile.

Si transformas los datos, indica que los modificaste.

## Datos tal cual

- Los datos se entregan **tal cual**, como los declaran las instituciones en el CPAT, sin garantía de que estén
  completos, actualizados o libres de errores.
- Solo se publican registros con código y validados por la autoridad de cada institución.
- Algunos campos pueden venir `null` porque la institución no respondió esa pregunta; `null` no equivale a `No`.
- Las transacciones son las informadas por cada institución para el año consultado.

## Límites de uso

- La API es de solo lectura y no requiere autenticación.
- Hay un límite de solicitudes por IP (hoy 60 por minuto, y 20 por minuto en `/transacciones`). Al superarlo la
  respuesta es 429 con `Retry-After`: espera ese tiempo antes de reintentar.
- Usa la caché condicional (`If-None-Match`) y la paginación por cursor en vez de descargar todo repetidamente.
- Se recomienda enviar el header `X-Client-Id` con el nombre de tu aplicación: no da acceso ni cambia el límite,
  pero nos permite ayudarte si algo falla.
- Se puede limitar o bloquear el acceso a quien afecte la disponibilidad del servicio para los demás.

## Cambios y deprecación

- Los cambios compatibles (un campo, un filtro opcional o un endpoint nuevos) se agregan en la versión vigente
  (`/cpat/v1`) sin aviso previo. Tu aplicación debe ignorar los campos que no conoce.
- Los cambios incompatibles (quitar o renombrar un campo o filtro, cambiar un tipo) se publican en una versión
  nueva (`/cpat/v2`). La versión anterior se marca como deprecada en la spec, responde con los headers
  `Deprecation` y `Sunset` (la fecha en que se apaga) y sigue funcionando hasta esa fecha.
- La especificación OpenAPI vigente está en `/openapi.json` y la documentación en `/docs`.
