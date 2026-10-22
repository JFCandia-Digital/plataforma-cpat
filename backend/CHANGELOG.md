# Change Log

Change log de todos los cambios relacionados al Back end de CPAT (monolito `backend/`).
Las versiones van sincronizadas con `frontend/CHANGELOG.md`: misma versión y fecha cuando un cambio toca ambos lados.

## version [4.0.15]-[2026-10-19]

### Security

- Token obligatorio en todo el API. El hook global (`exigir_jwt` en `app.py`) exige un JWT de acceso salvo en una lista blanca por nombre de endpoint: login ClaveÚnica (`/oauth`, `/callback/claveunica`, `/auth/exchange`, `/auth/local`, `/refresh`, `/logout`), `/health`, `/ready`, Swagger y los endpoints del notificador (protegidos con `X-API-Key`). Antes solo se exigía si llegaba el header `rut`: rutas de contenido (borrar documentos, ayudas, notificaciones, preguntas frecuentes), reportes (`/reports`, `/reports/<id>/content`, `/reports/jobs/<id>`) y auditoría respondían sin autenticación.

- Validación de `perfil` y `oae`. Si la petición trae esos headers, la combinación debe existir en `cpat.usuarios_instituciones_perfiles` para el rut del token; si no, 403 `perfil_invalido`. El administrador (perfil 1) puede indicar cualquier institución. Antes un usuario podía mandar `perfil: 1` y pasar los controles de administrador.

- Logout real y rotación del refresh token. Cada login crea una sesión (`sid`) que llevan todos sus tokens.
  - `POST /logout` (con el refresh token) revoca la sesión en Redis: sus access y refresh dejan de servir.
  - `/refresh` devuelve también un `refresh_token` nuevo, que vence cuando vencía el original: la sesión dura como máximo 9 h desde el login.
  - Si un refresh ya usado vuelve a llegar pasados 30 s, se revoca la sesión completa (401 `token_reused`).
  - Los tokens emitidos antes del cambio siguen sirviendo hasta que expiren.
  - Requiere el front 4.0.15, que guarda el refresh rotado y llama a `/logout`: desplegar ambos juntos.

- CORS limitado al origen del front (`BASE_URL`); antes aceptaba cualquier origen.

- Swagger (`/docs`, `/openapi.json`, `/docs-spec`) solo existe con `ENVIRONMENT` local, dev, devel o cert.

- Logs sin datos sensibles: no se registran el `state` ni la URL de ClaveÚnica, ni el header `Authorization` (`web_audit`), ni la `X-API-KEY` del servicio de correo.

- Imagen: `pip` del venv se actualiza en el build (26.0.1 tenía CVEs). `pip-audit` agregado al grupo dev de `pyproject.toml`.

### Fix

- `/refresh` respondía 401 si el cliente mandaba también el header `rut` (el hook lo validaba como access token).
https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/0a00310

- El 401 de token inválido trae el motivo real (`Only non-refresh tokens are allowed`, `Not enough segments`, etc.) en vez de "Signature verification failed." para todo. Token revocado responde 401 `token_revoked`.

- Tarea programada histórico: import `utils.create_cron_job` inexistente en el monolito (el job moría al iniciar); nombres de función del microservicio antiguo (`app.scripts...`) en el estado y listado de tareas; si `f_guardado_historico()` falla, la tarea queda `Pendiente` en vez de marcarse `Completada`; logs de administración visibles en el worker.
https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/6c7a189

## version [4.0.14]-[2026-10-15]

### Change

- Login ClaveÚnica: el callback ya no pone los tokens en la URL. Deja un código de un solo uso (60 s, Redis) que el front canjea en `POST /auth/exchange`. El `state` de OAuth queda atado a una cookie y sirve una sola vez. Usuarios inactivos no pueden entrar ni renovar sesión.
https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/705a557

- Access token de 15 min y refresh de 9 h.
https://github.com/digital-gob-cl/cpat-ms-backend-api/commit/78bef19
