# Migraciones en la base de production

Cómo dejar la base nueva de production (`cpat-production-cpat`) en el head de Alembic cuando parte de un volcado de la production antigua. Sirve para el corte a `cpat.gob.cl`, que va a cargar un volcado nuevo.

## Contexto

- La base de production se cargó con un volcado de la production antigua. Ese volcado viene marcado en `9611c2f091be`, una revisión que no estaba en el repositorio. `upgrade head` se detenía antes de correr cualquier archivo.
- #75 agregó `9611c2f091be` como revisión vacía después de `e7c1a9b04d22`. Con eso Alembic arranca, pero considera la base "en head" y no corre las migraciones que le faltan.
- El esquema del volcado coincide con la cadena hasta la revisión 166, `30d97ecce7f6`. Lo que falta empieza en la 167 (`modulos.url_path`), sigue en la 169 (`v_perfiles_permisos`) y termina en las funciones `public.*_res` de la 177 a la 189. Sin la vista y la columna, `check_permission` falla en casi todas las rutas con `relation "cpat.v_perfiles_permisos" does not exist`.
- El 2026-11-17 esos objetos se crearon a mano en production. La base quedó igual que staging, pero no por Alembic. Un volcado nuevo vuelve a traer el problema.

## Procedimiento

Desde `30d97ecce7f6`, `upgrade head` aplica las 24 migraciones de la 167 a la 190 y después `9611c2f091be`, que está vacía. `env.py` las corre en una sola transacción: si una falla, Postgres revierte todo, incluida la marca. Ninguna usa `CONCURRENTLY`. No hace falta cambiar código ni crear objetos a mano.

1. Cargar el volcado en `cpat-production-cpat`. Nunca en `rds-cpat-prod`.
2. Revisar que `cpat.alembic_version` diga `9611c2f091be`. Si dice otra cosa, parar: el procedimiento no aplica.
3. Desde un pod temporal en el namespace `cpat` del clúster de production, con la imagen de la release que está en production y las variables `DB_*` del Secret `cpat-backend`, en `/opt/cpat/backend/modules/migracion/migrations`:

   ```bash
   # Guarda: solo la base nueva, por su proxy.
   [ "$DB_HOST" = "cpat-production-cpat.proxy-ckgleucbscne.us-west-2.rds.amazonaws.com" ] || exit 2
   python -m alembic current          # 9611c2f091be (head)
   python -m alembic stamp 30d97ecce7f6
   python -m alembic upgrade head     # 167 → 190, después 9611c2f091be
   python -m alembic current          # 9611c2f091be (head)
   ```

   Si `upgrade head` falla, la transacción ya se revirtió. Volver la marca con `python -m alembic stamp 9611c2f091be` y revisar el error antes de reintentar.
4. Revisar, en una sesión de solo lectura, que existan `cpat.v_perfiles_permisos`, `cpat.modulos.url_path`, las 14 funciones `public.*_res` y el índice `cpat.transacciones_proc_anio_idx`.
5. Revisar en los logs del backend que no aparezca `UndefinedTable` ni `UndefinedColumn`.

No crear objetos a mano antes ni durante el procedimiento. Si ya existe alguno, la migración que lo crea falla con `DuplicateColumn` o `DuplicateTable` y se revierte todo.

## Ensayo antes del corte

Conviene ensayarlo sobre una copia antes de tocar la base:

1. Un Postgres 17 temporal en el namespace `cpat`, con `emptyDir`.
2. `pg_dump` de `cpat-production-cpat` hacia esa copia, con estructura completa y sin los datos de `cpat.respuestas`, `cpat.auditoria`, `historico.historicos_procedimientos`, `cpat.transacciones` y `cpat.respuestas_eliminadas`. Las migraciones 167–190 no tocan datos de esas tablas.
3. El paso 3 del procedimiento contra la copia.
4. Comparar el esquema con el de staging y borrar el pod.

Notas:

- El proxy de RDS rechaza opciones de conexión (`PGOPTIONS`). `pg_dump` ya lee en una transacción `REPEATABLE READ, READ ONLY`.
- La copia lleva datos personales (`cpat.usuarios`). Solo vive en el `emptyDir` del pod y se borra con él.

El ensayo del 2026-11-17 aplicó las 24 migraciones sin errores y dejó la vista, la columna, las funciones y el índice idénticos a staging.

## Diferencias con staging que no vienen de las migraciones

Vienen del origen de cada base: staging partió de cert y production de la production antigua. Ninguna migración las toca:

- `cpat.accesos`: el perfil 6 ve y descarga en el módulo 6 (reportes) en production, no en staging.
- `cpat.doc_ayuda`: 24 filas en production, 23 en staging.
- `cpat.f_calculo_brechas`, `cpat.f_max_correlativo_pa` y `historico.f_guardado_historico` tienen otro cuerpo. Production tiene la versión de la production antigua.

Si alguna debe quedar como en staging, el cambio va en una migración nueva, no a mano.
