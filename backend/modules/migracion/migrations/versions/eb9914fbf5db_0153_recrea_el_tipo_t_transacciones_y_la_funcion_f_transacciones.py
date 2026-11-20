"""0153_recrea el tipo cpat.t_transacciones y la función cpat.f_transacciones

Agrega a cpat.f_transacciones tres columnas al final: nivel_institucion,
ministerio y codigo_ministerio, con los mismos criterios que institucion.nivel,
institucion.ministerio e institucion.codigo_ministerio de cpat.v_registros.
Las otras 34 columnas, la firma y la lógica no cambian.

Orden: se elimina la función, se elimina el tipo y se crean el tipo nuevo y la
función nueva. public.f_transacciones_res (la copia antigua que dejó la
71d4ce3d860b) también depende del tipo: si existe, se guarda su definición en
una tabla temporal, se elimina antes del tipo y se vuelve a crear igual al final
con EXECUTE (las tres columnas nuevas le salen en NULL). Sin CASCADE: si otro objeto depende del tipo, la
migración falla en vez de borrarlo.

f_transacciones_old(integer, integer, integer) también depende del tipo en
staging, donde se creó a mano: ninguna migración la crea y nada del repo la usa.
Se elimina con IF EXISTS en public y en cpat (la conexión de alembic no fija
search_path, así que puede estar en cualquiera de los dos). No se recrea: su
definición no está en el repo y el downgrade no la vuelve a crear.

Los reportes del backend leen la función con SELECT *, pero exportan solo las
columnas de su lista de orden: las nuevas no aparecen en los archivos.

Revision ID: eb9914fbf5db
Revises: aa0cc5898a26
Create Date: 2026-11-19 19:30:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "eb9914fbf5db"
down_revision = "aa0cc5898a26"
branch_labels = None
depends_on = None

FIRMA_RES = "public.f_transacciones_res(integer, integer, integer)"

TIPO = r"""
CREATE TYPE cpat.t_transacciones AS (
    codigo_institucion character varying(30),
    nombre_institucion text,
    estado_registro text,
    validado_autoridad character varying(10),
    validado_ctd character varying(10),
    tipo_institucion character varying(50),
    detalle_tipo_institucion character varying(50),
    grupo_ltd character varying(50),
    sigla character varying(20),
    region character varying(200),
    tipologia_subdere character varying(50),
    id_registro integer,
    codigo_registro character varying(30),
    nombre_registro text,
    vigencia_canal character varying(50),
    canal_transaccional character varying(50),
    enero character varying(50),
    febrero character varying(50),
    marzo character varying(50),
    abril character varying(50),
    mayo character varying(50),
    junio character varying(50),
    julio character varying(50),
    agosto character varying(50),
    septiembre character varying(50),
    octubre character varying(50),
    noviembre character varying(50),
    diciembre character varying(50),
    total character varying(50),
    estado_transaccion_id integer,
    estado_transaccion text,
    clasificacion_bid character varying(10),
    afecta_ltd character varying(10),
    seguimiento_ltd text,
    nivel_institucion character varying(50),
    ministerio text,
    codigo_ministerio character varying(50)
)
"""

TIPO_ANTERIOR = r"""
CREATE TYPE cpat.t_transacciones AS (
    codigo_institucion character varying(30),
    nombre_institucion text,
    estado_registro text,
    validado_autoridad character varying(10),
    validado_ctd character varying(10),
    tipo_institucion character varying(50),
    detalle_tipo_institucion character varying(50),
    grupo_ltd character varying(50),
    sigla character varying(20),
    region character varying(200),
    tipologia_subdere character varying(50),
    id_registro integer,
    codigo_registro character varying(30),
    nombre_registro text,
    vigencia_canal character varying(50),
    canal_transaccional character varying(50),
    enero character varying(50),
    febrero character varying(50),
    marzo character varying(50),
    abril character varying(50),
    mayo character varying(50),
    junio character varying(50),
    julio character varying(50),
    agosto character varying(50),
    septiembre character varying(50),
    octubre character varying(50),
    noviembre character varying(50),
    diciembre character varying(50),
    total character varying(50),
    estado_transaccion_id integer,
    estado_transaccion text,
    clasificacion_bid character varying(10),
    afecta_ltd character varying(10),
    seguimiento_ltd text
)
"""

FUNCION = r"""
CREATE FUNCTION cpat.f_transacciones(_tipo_institucion integer, _id_institucion integer, _anio integer)
 RETURNS SETOF cpat.t_transacciones
 LANGUAGE plpgsql
 STABLE
 SET plan_cache_mode TO 'force_custom_plan'
AS $function$
/*
    Transacciones mensuales por procedimiento y canal.

    Parámetros:
      _tipo_institucion  0 = nivel central, 1 = municipios (se ignora si viene _id_institucion)
      _id_institucion    > 0: solo esa institución, con los canales declarados en la pregunta 27
                         0:   reporte general, con los canales que tienen transacciones en el año
      _anio              año a consultar

    Ejemplos:
      select * from cpat.f_transacciones(0, 0, 2024);    -- nivel central
      select * from cpat.f_transacciones(1, 0, 2024);    -- municipios
      select * from cpat.f_transacciones(1, 50, 2024);   -- una institución
*/
DECLARE
    _sin_info  constant varchar := 'Sin información';
    _por_inst  constant boolean := coalesce(_id_institucion > 0, false);
BEGIN
    RETURN QUERY
    WITH inst AS (
        SELECT ii.id, ii.codigo, ii.descripcion, ii.tipo, ii.sigla, ii.grupo_ltd, ii.region, ii.tipologia_subdere,
               ii.afecta_ley_21180, ii.seguimiento_ltd, ii.clasificacion_bid, ii.ministerio_seguimiento
          FROM cpat.instituciones ii
         WHERE CASE WHEN _por_inst            THEN ii.id = _id_institucion
                    WHEN _tipo_institucion = 0 THEN lower(ii.tipo) NOT IN ('mun','municipalidad')
                    ELSE lower(ii.tipo) IN ('mun','municipalidad')
               END
    ),
    periodo AS (
        SELECT coalesce(
            (SELECT p.id FROM cpat.periodos p WHERE p.fecha_inicio < now() AND p.fecha_fin > now() ORDER BY p.id DESC LIMIT 1),
            (SELECT p.id FROM cpat.periodos p WHERE p.fecha_fin < now() ORDER BY p.id DESC LIMIT 1)) AS id
    ),
    -- validado_ctd / validado_autoridad (antes f_detecta_cierre), una vez por institución
    cierre AS (
        SELECT pi.oae_id AS id_institucion,
               bool_or(pi.estado = 4) AS autoridad,
               bool_or(pi.estado = 5 AND pi.periodo_id = (SELECT id FROM periodo)) AS ctd
          FROM cpat.periodos_instituciones pi
         WHERE pi.oae_id IN (SELECT id FROM inst)
         GROUP BY pi.oae_id
    ),
    -- caso 1 (por institución): canales declarados vigentes en la pregunta 27
    proc_inst AS (
        SELECT pa.id AS id_registro, pa.codigo_procedimiento, pa.id_institucion,
               pa.nombre_proceso_administrativo, pa.estado AS estado_registro,
               c.id AS canal_id, c.canal, 'Vigente'::varchar AS vigencia_canal
          FROM cpat.procedimiento_administrativo pa
          JOIN cpat.respuestas r ON r.id_procedimiento = pa.id AND r.id_pregunta = 27
          JOIN cpat.canales c    ON c.id_respuesta = r.id_alternativa
         WHERE _por_inst
           AND pa.estado IN ('Pendiente','Completado')
           AND pa.activo = true
           AND pa.codigo_procedimiento IS NOT NULL
           AND pa.id_institucion = _id_institucion
    ),
    -- caso 2 (reporte general): canales con transacciones en el año
    proc_gral AS (
        SELECT t.codigo_procedimiento, t.oae AS id_institucion, t.canal AS canal_id, c.canal,
               pa.id AS id_registro, pa.nombre_proceso_administrativo, pa.estado AS estado_registro,
               CASE WHEN EXISTS (SELECT 1 FROM cpat.respuestas r
                                  WHERE r.id_procedimiento = pa.id
                                    AND r.id_alternativa = c.id_respuesta
                                    AND r.id_pregunta = c.id_pregunta::int)
                    THEN 'Vigente'::varchar ELSE 'No vigente'::varchar END AS vigencia_canal
          FROM cpat.transacciones t
          JOIN cpat.procedimiento_administrativo pa ON pa.id = t.id_procedimiento
          JOIN cpat.canales c ON c.id = t.canal
         WHERE NOT _por_inst
           AND pa.estado IN ('Pendiente','Completado')
           AND pa.activo = true
           AND pa.codigo_procedimiento IS NOT NULL
           AND t.anio = _anio
         GROUP BY t.codigo_procedimiento, t.oae, t.anio, t.canal, c.canal, c.id_respuesta, c.id_pregunta,
                  pa.id, pa.nombre_proceso_administrativo, pa.estado
    ),
    proc AS (
        SELECT id_registro, codigo_procedimiento, id_institucion, nombre_proceso_administrativo,
               estado_registro, canal_id, canal, vigencia_canal FROM proc_inst
        UNION ALL
        SELECT id_registro, codigo_procedimiento, id_institucion, nombre_proceso_administrativo,
               estado_registro, canal_id, canal, vigencia_canal FROM proc_gral
    ),
    -- estado de transacciones del año (antes f_estado_transacciones), todos los canales
    estado AS (
        SELECT t.id_procedimiento,
               CASE WHEN bool_or(t.cantidad > 0) THEN 4
                    WHEN bool_or(t.cantidad = 0) THEN 3
                    WHEN bool_or(t.cantidad < 0) THEN 2
                    ELSE 1 END AS id
          FROM cpat.transacciones t
         WHERE t.anio = _anio AND t.id_procedimiento IN (SELECT id_registro FROM proc)
         GROUP BY t.id_procedimiento
    ),
    -- cantidades por mes del canal; negativo = 'Sin información'
    meses AS (
        SELECT t.id_procedimiento, t.canal,
               max(CASE WHEN t.mes = 1  THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS enero,
               max(CASE WHEN t.mes = 2  THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS febrero,
               max(CASE WHEN t.mes = 3  THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS marzo,
               max(CASE WHEN t.mes = 4  THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS abril,
               max(CASE WHEN t.mes = 5  THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS mayo,
               max(CASE WHEN t.mes = 6  THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS junio,
               max(CASE WHEN t.mes = 7  THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS julio,
               max(CASE WHEN t.mes = 8  THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS agosto,
               max(CASE WHEN t.mes = 9  THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS septiembre,
               max(CASE WHEN t.mes = 10 THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS octubre,
               max(CASE WHEN t.mes = 11 THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS noviembre,
               max(CASE WHEN t.mes = 12 THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS diciembre,
               CASE WHEN bool_or(t.cantidad >= 0)
                    THEN (sum(t.cantidad) FILTER (WHERE t.cantidad >= 0))::varchar
                    ELSE _sin_info END AS total
          FROM cpat.transacciones t
         WHERE t.anio = _anio AND t.id_procedimiento IN (SELECT id_registro FROM proc)
         GROUP BY t.id_procedimiento, t.canal
    )
    SELECT
        i.codigo::varchar(30)                                         AS codigo_institucion,
        i.descripcion::text                                           AS nombre_institucion,
        p.estado_registro::text                                       AS estado_registro,
        (CASE WHEN c.autoridad THEN 'Sí' END)::varchar(10)            AS validado_autoridad,
        (CASE WHEN c.ctd THEN 'Sí' END)::varchar(10)                  AS validado_ctd,
        NULL::varchar(50)                                             AS tipo_institucion,
        i.tipo::varchar(50)                                           AS detalle_tipo_institucion,
        i.grupo_ltd::varchar(50)                                      AS grupo_ltd,
        i.sigla::varchar(20)                                          AS sigla,
        i.region::varchar(200)                                        AS region,
        i.tipologia_subdere::varchar(50)                              AS tipologia_subdere,
        p.id_registro::int                                            AS id_registro,
        p.codigo_procedimiento::varchar(30)                           AS codigo_registro,
        p.nombre_proceso_administrativo::text                         AS nombre_registro,
        p.vigencia_canal::varchar(50)                                 AS vigencia_canal,
        p.canal::varchar(50)                                          AS canal_transaccional,
        m.enero::varchar(50), m.febrero::varchar(50), m.marzo::varchar(50),
        m.abril::varchar(50), m.mayo::varchar(50), m.junio::varchar(50),
        m.julio::varchar(50), m.agosto::varchar(50), m.septiembre::varchar(50),
        m.octubre::varchar(50), m.noviembre::varchar(50), m.diciembre::varchar(50),
        m.total::varchar(50)                                          AS total,
        coalesce(e.id, 1)::int                                        AS estado_transaccion_id,
        (CASE coalesce(e.id, 1)
            WHEN 1 THEN 'No informa transacciones'
            WHEN 2 THEN 'Declara no tener información'
            WHEN 3 THEN 'Sin demanda'
            WHEN 4 THEN 'Informa transacciones' END)::text           AS estado_transaccion,
        (CASE WHEN i.clasificacion_bid THEN 'Sí' END)::varchar(10)    AS clasificacion_bid,
        (CASE i.afecta_ley_21180 WHEN '1' THEN 'Sí' WHEN '0' THEN 'No' END)::varchar(10) AS afecta_ltd,
        (CASE i.seguimiento_ltd
            WHEN '0' THEN 'No'
            WHEN '1' THEN 'Sí'
            WHEN '2' THEN 'Sí, Seguimiento Corfo'
            WHEN '3' THEN 'Sí, Seguimiento Hospitales'
            WHEN '4' THEN 'Sí, Voluntario' END)::text                AS seguimiento_ltd,
        -- Mismos criterios que institucion.nivel / ministerio / codigo_ministerio de cpat.v_registros
        (CASE WHEN lower(i.tipo::text) IN ('mun', 'municipalidad') THEN 'Municipalidad'
              ELSE 'Nivel central' END)::varchar(50)                  AS nivel_institucion,
        min.descripcion::text                                         AS ministerio,
        min.codigo::varchar(50)                                       AS codigo_ministerio
      FROM inst i
      LEFT JOIN cpat.instituciones min
             ON min.id = CASE WHEN i.ministerio_seguimiento::text ~ '^[0-9]+$' THEN i.ministerio_seguimiento::integer END
      JOIN proc p        ON p.id_institucion = i.id
      LEFT JOIN cierre c ON c.id_institucion = i.id
      LEFT JOIN estado e ON e.id_procedimiento = p.id_registro
      LEFT JOIN meses m  ON m.id_procedimiento = p.id_registro AND m.canal = p.canal_id
     ORDER BY i.descripcion ASC, p.nombre_proceso_administrativo ASC, p.id_registro, p.canal_id;
END;
$function$
"""

FUNCION_ANTERIOR = r"""
CREATE FUNCTION cpat.f_transacciones(_tipo_institucion integer, _id_institucion integer, _anio integer)
 RETURNS SETOF cpat.t_transacciones
 LANGUAGE plpgsql
 STABLE
 SET plan_cache_mode TO 'force_custom_plan'
AS $function$
/*
    Transacciones mensuales por procedimiento y canal.

    Parámetros:
      _tipo_institucion  0 = nivel central, 1 = municipios (se ignora si viene _id_institucion)
      _id_institucion    > 0: solo esa institución, con los canales declarados en la pregunta 27
                         0:   reporte general, con los canales que tienen transacciones en el año
      _anio              año a consultar

    Ejemplos:
      select * from cpat.f_transacciones(0, 0, 2024);    -- nivel central
      select * from cpat.f_transacciones(1, 0, 2024);    -- municipios
      select * from cpat.f_transacciones(1, 50, 2024);   -- una institución
*/
DECLARE
    _sin_info  constant varchar := 'Sin información';
    _por_inst  constant boolean := coalesce(_id_institucion > 0, false);
BEGIN
    RETURN QUERY
    WITH inst AS (
        SELECT ii.id, ii.codigo, ii.descripcion, ii.tipo, ii.sigla, ii.grupo_ltd, ii.region, ii.tipologia_subdere,
               ii.afecta_ley_21180, ii.seguimiento_ltd, ii.clasificacion_bid
          FROM cpat.instituciones ii
         WHERE CASE WHEN _por_inst            THEN ii.id = _id_institucion
                    WHEN _tipo_institucion = 0 THEN lower(ii.tipo) NOT IN ('mun','municipalidad')
                    ELSE lower(ii.tipo) IN ('mun','municipalidad')
               END
    ),
    periodo AS (
        SELECT coalesce(
            (SELECT p.id FROM cpat.periodos p WHERE p.fecha_inicio < now() AND p.fecha_fin > now() ORDER BY p.id DESC LIMIT 1),
            (SELECT p.id FROM cpat.periodos p WHERE p.fecha_fin < now() ORDER BY p.id DESC LIMIT 1)) AS id
    ),
    -- validado_ctd / validado_autoridad (antes f_detecta_cierre), una vez por institución
    cierre AS (
        SELECT pi.oae_id AS id_institucion,
               bool_or(pi.estado = 4) AS autoridad,
               bool_or(pi.estado = 5 AND pi.periodo_id = (SELECT id FROM periodo)) AS ctd
          FROM cpat.periodos_instituciones pi
         WHERE pi.oae_id IN (SELECT id FROM inst)
         GROUP BY pi.oae_id
    ),
    -- caso 1 (por institución): canales declarados vigentes en la pregunta 27
    proc_inst AS (
        SELECT pa.id AS id_registro, pa.codigo_procedimiento, pa.id_institucion,
               pa.nombre_proceso_administrativo, pa.estado AS estado_registro,
               c.id AS canal_id, c.canal, 'Vigente'::varchar AS vigencia_canal
          FROM cpat.procedimiento_administrativo pa
          JOIN cpat.respuestas r ON r.id_procedimiento = pa.id AND r.id_pregunta = 27
          JOIN cpat.canales c    ON c.id_respuesta = r.id_alternativa
         WHERE _por_inst
           AND pa.estado IN ('Pendiente','Completado')
           AND pa.activo = true
           AND pa.codigo_procedimiento IS NOT NULL
           AND pa.id_institucion = _id_institucion
    ),
    -- caso 2 (reporte general): canales con transacciones en el año
    proc_gral AS (
        SELECT t.codigo_procedimiento, t.oae AS id_institucion, t.canal AS canal_id, c.canal,
               pa.id AS id_registro, pa.nombre_proceso_administrativo, pa.estado AS estado_registro,
               CASE WHEN EXISTS (SELECT 1 FROM cpat.respuestas r
                                  WHERE r.id_procedimiento = pa.id
                                    AND r.id_alternativa = c.id_respuesta
                                    AND r.id_pregunta = c.id_pregunta::int)
                    THEN 'Vigente'::varchar ELSE 'No vigente'::varchar END AS vigencia_canal
          FROM cpat.transacciones t
          JOIN cpat.procedimiento_administrativo pa ON pa.id = t.id_procedimiento
          JOIN cpat.canales c ON c.id = t.canal
         WHERE NOT _por_inst
           AND pa.estado IN ('Pendiente','Completado')
           AND pa.activo = true
           AND pa.codigo_procedimiento IS NOT NULL
           AND t.anio = _anio
         GROUP BY t.codigo_procedimiento, t.oae, t.anio, t.canal, c.canal, c.id_respuesta, c.id_pregunta,
                  pa.id, pa.nombre_proceso_administrativo, pa.estado
    ),
    proc AS (
        SELECT id_registro, codigo_procedimiento, id_institucion, nombre_proceso_administrativo,
               estado_registro, canal_id, canal, vigencia_canal FROM proc_inst
        UNION ALL
        SELECT id_registro, codigo_procedimiento, id_institucion, nombre_proceso_administrativo,
               estado_registro, canal_id, canal, vigencia_canal FROM proc_gral
    ),
    -- estado de transacciones del año (antes f_estado_transacciones), todos los canales
    estado AS (
        SELECT t.id_procedimiento,
               CASE WHEN bool_or(t.cantidad > 0) THEN 4
                    WHEN bool_or(t.cantidad = 0) THEN 3
                    WHEN bool_or(t.cantidad < 0) THEN 2
                    ELSE 1 END AS id
          FROM cpat.transacciones t
         WHERE t.anio = _anio AND t.id_procedimiento IN (SELECT id_registro FROM proc)
         GROUP BY t.id_procedimiento
    ),
    -- cantidades por mes del canal; negativo = 'Sin información'
    meses AS (
        SELECT t.id_procedimiento, t.canal,
               max(CASE WHEN t.mes = 1  THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS enero,
               max(CASE WHEN t.mes = 2  THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS febrero,
               max(CASE WHEN t.mes = 3  THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS marzo,
               max(CASE WHEN t.mes = 4  THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS abril,
               max(CASE WHEN t.mes = 5  THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS mayo,
               max(CASE WHEN t.mes = 6  THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS junio,
               max(CASE WHEN t.mes = 7  THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS julio,
               max(CASE WHEN t.mes = 8  THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS agosto,
               max(CASE WHEN t.mes = 9  THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS septiembre,
               max(CASE WHEN t.mes = 10 THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS octubre,
               max(CASE WHEN t.mes = 11 THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS noviembre,
               max(CASE WHEN t.mes = 12 THEN CASE WHEN t.cantidad >= 0 THEN t.cantidad::varchar ELSE _sin_info END END) AS diciembre,
               CASE WHEN bool_or(t.cantidad >= 0)
                    THEN (sum(t.cantidad) FILTER (WHERE t.cantidad >= 0))::varchar
                    ELSE _sin_info END AS total
          FROM cpat.transacciones t
         WHERE t.anio = _anio AND t.id_procedimiento IN (SELECT id_registro FROM proc)
         GROUP BY t.id_procedimiento, t.canal
    )
    SELECT
        i.codigo::varchar(30)                                         AS codigo_institucion,
        i.descripcion::text                                           AS nombre_institucion,
        p.estado_registro::text                                       AS estado_registro,
        (CASE WHEN c.autoridad THEN 'Sí' END)::varchar(10)            AS validado_autoridad,
        (CASE WHEN c.ctd THEN 'Sí' END)::varchar(10)                  AS validado_ctd,
        NULL::varchar(50)                                             AS tipo_institucion,
        i.tipo::varchar(50)                                           AS detalle_tipo_institucion,
        i.grupo_ltd::varchar(50)                                      AS grupo_ltd,
        i.sigla::varchar(20)                                          AS sigla,
        i.region::varchar(200)                                        AS region,
        i.tipologia_subdere::varchar(50)                              AS tipologia_subdere,
        p.id_registro::int                                            AS id_registro,
        p.codigo_procedimiento::varchar(30)                           AS codigo_registro,
        p.nombre_proceso_administrativo::text                         AS nombre_registro,
        p.vigencia_canal::varchar(50)                                 AS vigencia_canal,
        p.canal::varchar(50)                                          AS canal_transaccional,
        m.enero::varchar(50), m.febrero::varchar(50), m.marzo::varchar(50),
        m.abril::varchar(50), m.mayo::varchar(50), m.junio::varchar(50),
        m.julio::varchar(50), m.agosto::varchar(50), m.septiembre::varchar(50),
        m.octubre::varchar(50), m.noviembre::varchar(50), m.diciembre::varchar(50),
        m.total::varchar(50)                                          AS total,
        coalesce(e.id, 1)::int                                        AS estado_transaccion_id,
        (CASE coalesce(e.id, 1)
            WHEN 1 THEN 'No informa transacciones'
            WHEN 2 THEN 'Declara no tener información'
            WHEN 3 THEN 'Sin demanda'
            WHEN 4 THEN 'Informa transacciones' END)::text           AS estado_transaccion,
        (CASE WHEN i.clasificacion_bid THEN 'Sí' END)::varchar(10)    AS clasificacion_bid,
        (CASE i.afecta_ley_21180 WHEN '1' THEN 'Sí' WHEN '0' THEN 'No' END)::varchar(10) AS afecta_ltd,
        (CASE i.seguimiento_ltd
            WHEN '0' THEN 'No'
            WHEN '1' THEN 'Sí'
            WHEN '2' THEN 'Sí, Seguimiento Corfo'
            WHEN '3' THEN 'Sí, Seguimiento Hospitales'
            WHEN '4' THEN 'Sí, Voluntario' END)::text                AS seguimiento_ltd
      FROM inst i
      JOIN proc p        ON p.id_institucion = i.id
      LEFT JOIN cierre c ON c.id_institucion = i.id
      LEFT JOIN estado e ON e.id_procedimiento = p.id_registro
      LEFT JOIN meses m  ON m.id_procedimiento = p.id_registro AND m.canal = p.canal_id
     ORDER BY i.descripcion ASC, p.nombre_proceso_administrativo ASC, p.id_registro, p.canal_id;
END;
$function$
"""


def _recrear(tipo: str, funcion: str) -> None:
    # Guarda la definición de la copia antigua, si existe en este ambiente, para volver a crearla igual
    op.execute("DROP TABLE IF EXISTS pg_temp._f_transacciones_res")
    op.execute(
        f"""
        CREATE TEMP TABLE _f_transacciones_res ON COMMIT DROP AS
        SELECT pg_get_functiondef(f) AS definicion
          FROM to_regprocedure('{FIRMA_RES}') AS f
         WHERE f IS NOT NULL
        """
    )
    op.execute(f"DROP FUNCTION IF EXISTS {FIRMA_RES}")
    # Copia hecha a mano en staging que también depende del tipo; no se usa y no se recrea
    op.execute("DROP FUNCTION IF EXISTS public.f_transacciones_old(integer, integer, integer)")
    op.execute("DROP FUNCTION IF EXISTS cpat.f_transacciones_old(integer, integer, integer)")
    op.execute("DROP FUNCTION IF EXISTS cpat.f_transacciones(integer, integer, integer)")
    op.execute("DROP TYPE IF EXISTS cpat.t_transacciones")
    op.execute(tipo)
    op.execute(funcion)
    op.execute(
        """
        DO $$
        DECLARE
            v_definicion text;
        BEGIN
            SELECT definicion INTO v_definicion FROM pg_temp._f_transacciones_res;
            IF v_definicion IS NOT NULL THEN
                EXECUTE v_definicion;
            END IF;
        END
        $$
        """
    )
    op.execute("DROP TABLE pg_temp._f_transacciones_res")


def upgrade():
    _recrear(TIPO, FUNCION)


def downgrade():
    # Vuelve al tipo de 34 columnas y a la función de la 71d4ce3d860b
    _recrear(TIPO_ANTERIOR, FUNCION_ANTERIOR)
