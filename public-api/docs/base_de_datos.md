# Base de datos de la API pública

La API pública se conecta con un rol propio, de solo lectura, distinto del usuario del backend. Este documento
lo describe para crearlo en cada ambiente. **En cert y production lo crea Infra**; la API no crea roles ni
migraciones.

## Requisitos

- La base tiene que estar al menos en la migración **0165** (`b037539a2cf6`): la vista `cpat.v_registros` con
  `tipo_procedimiento`, la función `cpat.f_transacciones` de la 0153 y `cpat.alternativas.descripcion_api`.
  `just public-api-drift` lo verifica y nombra la migración que falte.
- Las credenciales del rol van en las variables `PUBLIC_API_DB_*` (ver `.env.example`), **nunca** las `DB_*` del
  backend. En cert y production van como secreto, distinto del del backend.

## Variables

| Variable | Qué es |
|---|---|
| `PUBLIC_API_DB_HOST` / `PUBLIC_API_DB_PORT` | Host y puerto (en cert/production, el endpoint de RDS Proxy) |
| `PUBLIC_API_DB_USER` / `PUBLIC_API_DB_PASS` | El rol de este documento y su clave |
| `PUBLIC_API_DB_DATABASE` | La base de CPAT |
| `PUBLIC_API_DB_TARGET_SESSION_ATTRS` | Opcional (`read-write`, `any`…), como en el backend |
| `PUBLIC_API_DB_STATEMENT_TIMEOUT_MS` | Tope por consulta (15000 por defecto) |

Cada conexión fija `search_path`, solo lectura, `statement_timeout`, `DateStyle` y `application_name =
'cpat-public-api'` con `SET` al conectarse, no con `options` en la URL: RDS Proxy rechaza ese parámetro.

## Crear el rol

La clave se pasa como variable de `psql` (`-v clave=...`), así no queda en el repo ni en el historial del
archivo. Ejecuta el bloque con un usuario administrador, conectado a la base de CPAT.

En local, contra la base del `.env`:

```bash
# Copia el bloque SQL de abajo (entre "-- inicio rol" y "-- fin rol") a rol.sql, y luego:
psql "host=localhost port=5433 dbname=<base> user=<admin>" -v ON_ERROR_STOP=1 -v clave='<clave del rol>' -f rol.sql
```

Después pon esa clave en `PUBLIC_API_DB_PASS` del `.env` y corre `just public-api-drift` para verificar los
permisos.

```sql
-- inicio rol
CREATE ROLE cpat_public_api LOGIN PASSWORD :'clave' CONNECTION LIMIT 20;

-- Defensa extra: aunque la API ya fija estos valores en cada conexión, el rol los trae por defecto.
ALTER ROLE cpat_public_api SET default_transaction_read_only = on;
ALTER ROLE cpat_public_api SET statement_timeout = '15s';
ALTER ROLE cpat_public_api SET idle_in_transaction_session_timeout = '30s';
ALTER ROLE cpat_public_api SET search_path = cpat;

GRANT USAGE ON SCHEMA cpat TO cpat_public_api;

-- Registros: la vista ya filtra lo publicable.
GRANT SELECT ON cpat.v_registros TO cpat_public_api;

-- Preguntas y respuestas: solo las columnas que publica la API.
GRANT SELECT (id_pregunta, pregunta, seccion, aplicacion, llave_api, descripcion_api, busqueda_api, secuencia,
              fecha_actualizacion)
    ON cpat.preguntas TO cpat_public_api;
GRANT SELECT (id_pregunta, id_alternativa, labels, descripcion_api, orden_alternativa)
    ON cpat.alternativas TO cpat_public_api;

-- Transacciones: cpat.f_transacciones corre con los permisos de quien la llama, así que el rol necesita leer
-- las tablas que ella consulta. También las usan los validadores de caché.
GRANT SELECT ON cpat.instituciones, cpat.procedimiento_administrativo, cpat.transacciones, cpat.respuestas,
                cpat.canales, cpat.periodos, cpat.periodos_instituciones
    TO cpat_public_api;
GRANT EXECUTE ON FUNCTION cpat.f_transacciones(integer, integer, integer) TO cpat_public_api;
-- fin rol
```

## Cuidado: regenerar la vista borra el permiso

`cpat.f_generar_llaves_v_registros()` hace `DROP VIEW` y `CREATE VIEW` de `cpat.v_registros`. Al recrearla, el
`GRANT SELECT ON cpat.v_registros` se pierde y la API responde 503 en registros. Después de regenerar la vista
(o de una migración que lo haga), vuelve a ejecutar:

```sql
GRANT SELECT ON cpat.v_registros TO cpat_public_api;
```

Lo mismo con una columna nueva de `preguntas` o `alternativas` que la API empiece a publicar: el permiso es por
columna. El test de deriva (`just public-api-drift`) nombra el permiso que falte.

## Por qué el rol lee tablas internas

`cpat.f_transacciones` es `SECURITY INVOKER`: corre con los permisos de quien la llama, así que el rol necesita
`SELECT` sobre las tablas que lee, incluida `cpat.respuestas`. A futuro conviene un wrapper `SECURITY DEFINER`
en una migración del backend, para que al rol le baste con `EXECUTE`.

## Verificar

- `just public-api-drift`: con el rol de la API, compara permisos, columnas y tipos con lo que espera el código.
- `just public-api-test-integration`: crea el rol con el bloque de este archivo en un Postgres desechable y
  prueba que lee lo que necesita, que no puede leer `cpat.usuarios` ni columnas no publicadas, y que no puede
  escribir.
