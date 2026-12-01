# Base de datos de la API pública

La API pública se conecta con un rol propio, de solo lectura, distinto del usuario del backend. Este documento
lo describe para que Infra lo cree en cada ambiente (cert y production). La API no crea roles ni migraciones.

> Se completa en la fase 5 (variables, RDS Proxy y operación). El bloque del rol ya es el definitivo: el test de
> integración lo ejecuta tal cual, así que si se cambia aquí, el test lo verifica.

## Crear el rol

Reemplaza `CAMBIAR_CLAVE` por la clave real (guárdala como secreto `PUBLIC_API_DB_PASS`, no en el repo) y
ejecuta el bloque con un usuario administrador, conectado a la base de CPAT.

```sql
-- inicio rol
CREATE ROLE cpat_public_api LOGIN PASSWORD 'CAMBIAR_CLAVE' CONNECTION LIMIT 20;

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
