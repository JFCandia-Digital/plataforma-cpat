# Change Log

Change log de todos los cambios relacionados al Front end de CPAT

## version [4.0.15]-[2026-10-19]

### Security

- HTML del servidor saneado antes de pintarlo con `v-html`: encabezados de páginas, ayuda y notificaciones (21 vistas). `safeRichText` (`helpers/richText.js`) pasa a usar `DOMParser` con lista blanca de etiquetas de Quill; la versión anterior con expresiones regulares dejaba pasar `<img/src=x/onerror=...>`.

- Rotación del refresh token: el interceptor de 401 y la renovación cada 13 min guardan el `refresh_token` nuevo que devuelve `/refresh`. Requiere el API 4.0.15 (ver `backend/CHANGELOG.md`): desplegar ambos juntos.

- Logout: antes de ir a ClaveÚnica se llama a `POST /logout` para revocar la sesión en el API (`fetch` con `keepalive`).

- CSP en nginx (`frontend/nginx.conf`): nonce por request para los scripts inline de Nuxt, sin `'unsafe-inline'` en `script-src`. Permite Iconify, URLs prefirmadas de S3, YouTube, Google Fonts y el worker de pdf.js.

## version [4.0.14]-[2026-10-15]

### Change

- Login ClaveÚnica: `/auth/callback` recibe `?code=` y lo canjea en `POST /auth/exchange` por los tokens; ya no lee `token`, `refresh_token` ni `rut` de la URL. `API_OAUTH` debe usar el mismo host que `CLAVE_UNICA_REDIRECT_URI` del API (en el notebook, `localhost`).
  https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/705a557

- Uso del refresh token: el access dura 15 min y se renueva a los 13 min. Inactividad baja a 30 min y se mide contra el reloj real (funciona aunque la pestaña haya estado suspendida).
  https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/78bef19

### Fix

- Logout: la página final ya no redirige a `LOGOUT_WEB` (apuntaba a sí misma y generaba un loop).
  https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/60e33f7

## version [4.0.13]-[2026-09-24]

### Add

- Trazas del navegador con OpenTelemetry hacia `/otlp` (nginx las reenvía a Alloy). En el notebook quedan apagadas.

## version [4.0.13]-[2026-06-10]

### Change

- Migración nuxt de v3.7.0 a v4.6.0
  https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/b959a94fe8283a5b3f79e84884f1ef223396a896

## version [4.0.12]-[2026-06-10]

### Change

- Incidencia en preguntas de sección interoperabilidad
  https://github.com/digital-gob-cl/cpat-front/commit/12661c89c0aba64117a8b2f3af1df3deff71d9cd

## version [4.0.11]-[2026-04-21]

### Add

- Nueva sección de estadisticas
  https://app.asana.com/1/633779818442782/project/1207000543427439/task/1213229067919662

- Nueva pregunta de expediente electrónico en formulario de caracterización
  https://app.asana.com/1/633779818442782/project/1207000543427439/task/1213682817086361

### Change

- Modificaciones en pregunta de notificaciones en formulario decaracterización
  https://app.asana.com/1/633779818442782/project/1207000543427439/task/1213271963466512

- Modificaciones en pregunta de ClaveÚnica en formulario decaracterización
  https://app.asana.com/1/633779818442782/project/1207000543427439/task/1213682817086358

- Modificación de mensajes en flujo de transacciones
  https://app.asana.com/1/633779818442782/project/1207000543427439/task/1213682817086368

## version [4.0.10]-[2025-11-20]

### Change

- Mejoras en pantalla de acceso
  https://github.com/digital-gob-cl/cpat-front/commit/8bed2b7b9bbc522db449e258ce0b829f5b5de21d

- Mejoras en card de envío
  https://github.com/digital-gob-cl/cpat-front/commit/24070f3cd977de4a533b12666da8ade7723ee12e

## version [4.0.9]-[2025-09-24]

### Add

- Se agrega información de cumplimiento de la fase de preparación en home de usuarios
  https://github.com/digital-gob-cl/cpat-front/commit/540c47f33f6062a97c2e7fbf08c873334906c748

- Se agregar opción en select de periodos para periodo de cumplimiento de fase de preparación
  https://github.com/digital-gob-cl/cpat-front/commit/8cd583bf326f7328916e064d9c46b9ce02f66b78

### Change

- Se actualiza limpieza de saltos de linea en los input textarea
  https://github.com/digital-gob-cl/cpat-front/commit/f3093ac4beede28a31e368dd9dabd4e3c3cd3f41

## version [4.0.8]-[2025-06-24]

### Add

- Se agrega nuevo reporte de diagnóstico
  https://github.com/digital-gob-cl/cpat-front/commit/0e9b55760d7962aa24ab54eef7268323ca699abf

- Se agrega mantenedor para reporte de diagnóstico
  https://github.com/digital-gob-cl/cpat-front/commit/45b530352424663a3858275ab6e43abf6676e3eb

### Change

- Cambios para mostrar reporte de brechas solo a instituciones del indicador que hayan cerrado su proceso
  https://github.com/digital-gob-cl/cpat-front/commit/5b22f1a160a0ad52da11c4c6b42aedbfb7df2c44

- Se elimina canal de autoatención de grafico de transacciones
  https://github.com/digital-gob-cl/cpat-front/commit/4d57f4aafaaae02f6b7b7fd69bb651f645cc8974

- Cambios de texto en plataforma referentes al reporte de diagnóstico
  https://github.com/digital-gob-cl/cpat-front/commit/45b530352424663a3858275ab6e43abf6676e3eb

## version [4.0.7]-[2025-04-28]

### Change

- Se agrega validacion para no ver usuarios con rut de otras instituciones
  https://github.com/digital-gob-cl/cpat-front/commit/43725fb36a0e6a5de4bac1995ece122bc364b0a9

- Cambio de instrucción en modal de cálculo de digitalización
  https://github.com/digital-gob-cl/cpat-front/commit/ad986f1c15ad13682e69a9eaf9b485a05d5d3602

- Se agregan indices para nuevos reportes institucionales
  https://github.com/digital-gob-cl/cpat-front/commit/36ee8291803019894214f6dddee7ea7764bc301a

## version [4.0.6]-[2025-03-10]

### Change

- Cambio en componente para preguntas de tipo numericas
  https://github.com/digital-gob-cl/cpat-front/commit/77850b0c4c76579b9333a17dda3e16e4ea1f7bc7

- Corrección de error en eliminación en pregunta de pago y marco normativo
  https://github.com/digital-gob-cl/cpat-front/commit/02f04148dbd21541c5daf54fe28fdb7d2a166dff

- Ajuste de contenido en home
  https://github.com/digital-gob-cl/cpat-front/commit/5d1614cbc139c22cd29a7e144636581d9ff5bdab

- Se comenta pie de pagina en bajada de contenido para perfiles institucionales en el home
  https://github.com/digital-gob-cl/cpat-front/commit/0cdedeb85cb260801858aa571d8589582fc99c55

- Cambios para bajada de texto del home
  https://github.com/digital-gob-cl/cpat-front/commit/a04fe15c6cc20afeba6f5ce38e0839a649f98dd1

- Corrección de error en footer
  https://github.com/digital-gob-cl/cpat-front/commit/e0d22afda2d539db10710f7e046b6f6ee7ad987d

- Corrección en descarga de documentos en sección de recursos informativos
  https://github.com/digital-gob-cl/cpat-front/commit/35cc92062cf12db7bee6eb4356f1abcf29ef13bd

- Fix en deshabilitación de formulario cuando cierra el periodo
  https://github.com/digital-gob-cl/cpat-front/commit/cec3b4ed0bbae598ff9ce098f8d33bda9e32cfd5

- Se habilita boton de creación de PA y refactor Front para envío de notificaciones
  https://github.com/digital-gob-cl/cpat-front/commit/6ab2d790d67bd3b35519dfe059a335159b815a57

- Se agrega tipo de notificación en creación de notificaciones creadas por el admin
  https://github.com/digital-gob-cl/cpat-front/commit/b7bcca80a60ced0486d1d3b8b95d7003180031a6

- Actualización en gráfico de transacciones para mostrar meses dinamicos
  https://github.com/digital-gob-cl/cpat-front/commit/b7a00c85444520a6d55ac1a4ec2ca629ec83d9f4

- Refactor en menú para eliminar modales multiples
  https://github.com/digital-gob-cl/cpat-front/commit/f2f1fdc96252742dc99e2d3b1eed9f9f4bbce5d2

### Add

- Se agrega versión de NODE en despliegue
  https://github.com/digital-gob-cl/cpat-front/commit/64d9c8f6f34bc7a38064b727193e030a86cb6419

## version [4.0.5]-[2024-12-10]

### Change

- Fix en pregunta de Marco Normativo
  https://github.com/digital-gob-cl/cpat-front/commit/ad5093e677de1508f3716bd68d3b37d2d6f12dc9

## version [4.0.4]-[2024-11-27]

### Change

- Cambio de tiempo para el refresh token de CU
  https://github.com/digital-gob-cl/cpat-front/commit/8cb1a7f648cf098e1ee627a6fb58c99338837e47

- Fix en pregunta clonable de pago
  https://github.com/digital-gob-cl/cpat-front/commit/af24f87b110267f69ed7deeeb9771b9ca39670d8

- Fix en conteo de equipo de CTD
  https://github.com/digital-gob-cl/cpat-front/commit/e74e36e7c7f921a269d49b5a7e46a1a398b589da

- Fix en pregunta clonable de marco normativo
  https://github.com/digital-gob-cl/cpat-front/commit/3410a5ed48e09dca472e6ca759a0f57132300d5f

- Refactor en función para contar equipo de trabajo del CTD
  https://github.com/digital-gob-cl/cpat-front/commit/f396838d78568af060c07ac1241d5803e950bc18

- Nueva sección de recursos informativos
  https://github.com/digital-gob-cl/cpat-front/commit/2ba25d06ccd2327af14571d4bdb090fe1390fc94

## version [4.0.3]-[2024-09-03]

### Change

- Fix en menú de usuarios
  https://github.com/digital-gob-cl/cpat-front/commit/2615062b5707147a58aa42d158dab00e7dd25d91

- Fix en pregunta de autenticación
  https://github.com/digital-gob-cl/cpat-front/commit/364090c1bd88c065bc4267ead0049631e750ad74

- Correcciones de texto en módulo de transacciones
  https://github.com/digital-gob-cl/cpat-front/commit/3965f3f57baf859639f338e6b4ed5dc512681b6e

- Se agrega formato de fecha y hora en mantenedor de procesos
  https://github.com/digital-gob-cl/cpat-front/commit/8943faf26d1f7d79aeaa10f982b7f27ea510297c

- Se agrega mantenedor de preguntas frecuentes
  https://github.com/digital-gob-cl/cpat-front/commit/d8983a713d88f98021a14cbe6c0d756fce6770ef

- Optimización en modulo de transacciones para ocultar filtro de instituciones
  https://github.com/digital-gob-cl/cpat-front/commit/5e3f99b6a36dfc5e7face4305025cf6c9c93b1d0

-Se agrega reporte de indicador a modulo de reportes
https://github.com/digital-gob-cl/cpat-front/commit/ab7f365da9434105dcf3ad3fcc66938cf34f13c0

- Optimización para mostrar mensajes de error provenientes desde el backend en formulario de caracterización
  https://github.com/digital-gob-cl/cpat-front/commit/4db076b43223b93c47ae96df3abda84d428fe1f0

- Se agrega ordenamiento en tabla de procedimientos administrativos
  https://github.com/digital-gob-cl/cpat-front/commit/51b4a722dd6d33793475a5e90dd33036530dbfa7

- Se agrega el campo nombre del registro en el objecto que se envía en la llamada
  https://github.com/digital-gob-cl/cpat-front/commit/8d7fd94cf6b4351df95d288cf0a8f1508b081804

- Se agrega validación en boton de crear pa para evitar duplicados
  https://github.com/digital-gob-cl/cpat-front/commit/a4cafc9cbfef88c83eb8b7b81f526ce16145a611

- Se corrige la carga de recursos informativos
  https://github.com/digital-gob-cl/cpat-front/commit/2fdec1bb49b4970e1951884115caec6b7e23de28

- Se corrige la descarga de recursos informativos
  https://github.com/digital-gob-cl/cpat-front/commit/b0af0fc54c512cbea420b48ba1c172cd5328683e

- Se instala Maze Snippet
  https://github.com/digital-gob-cl/cpat-front/commit/93512fc5fff059630ce4e5ca036e042549b6713e

## version [4.0.2]-[2024-05-29]

### Change

- Agregar información adicional para el calculo de las estadisticas
  https://github.com/digital-gob-cl/cpat-front/commit/f35a2a17fbeef7a5d45d5e56b641b2794ac722e0

- Modificar palabra en módulo del menú principal de la aplicación
  https://github.com/digital-gob-cl/cpat-front/commit/a0694acaf5d22c86a4689b0a9abeb6d0d3f44b92

- Cambio en paginación de Procedimientos
  https://github.com/digital-gob-cl/cpat-front/commit/1ad9730d2614d77ef77941e0db642dfe12580fe4

- Cambio de color de exito para procedimientos completados
  https://github.com/digital-gob-cl/cpat-front/commit/d4a6950237b6cd652acdec754c6dee5adfe16194

- Agregar distintivo a PA con estándar Ley TD
  https://github.com/digital-gob-cl/cpat-front/commit/07887923cbd15257cda885551119d8e57084bd00

- Modificaciones al componente de checkbox para nuevas reglas de autenticación digital
  https://github.com/digital-gob-cl/cpat-front/commit/2d825c473031734b4e45c45c96c776d87fd412e6

- Ocultar reporte de transacciones
  https://github.com/digital-gob-cl/cpat-front/commit/4c3c07d961e7c55979eb7521076b176c77f59552

- Cambiar texto en estado de avance cuando la autoridad o ctd cierra un periodo, pero este aún sigue vigente
  https://github.com/digital-gob-cl/cpat-front/commit/2f24542d06b328f0b88f1b88d02c4dd1ac7be4a9

- Correcciones en estadisticas del home
  https://github.com/digital-gob-cl/cpat-front/commit/096fbbcdd93775273ccc4969ca180cd8c17e3194

- Cambiar icono de CPAT
  https://github.com/digital-gob-cl/cpat-front/commit/f8b87d5d885473fd426803424fcf772913239f4a
