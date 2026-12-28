"""optimiza f_transacciones

Reemplaza cpat.f_transacciones por una versión basada en conjuntos: sin cursores, sin SQL
armado por concatenación y sin llamadas por fila a f_detecta_cierre ni f_estado_transacciones.
Misma firma, mismas columnas y mismo orden de filas.

Revision ID: 71d4ce3d860b
Revises: b6da4cc355e1
Create Date: 2026-11-05 15:08:59.912938

"""

from alembic import op  # type: ignore[import-not-found]
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "71d4ce3d860b"
down_revision = "b6da4cc355e1"
branch_labels = None
depends_on = None


def _asegurar_tipo() -> None:
    # El tipo venía del volcado. La 0153 lo recrea después con tres columnas más;
    # aquí hace falta la forma anterior para CREATE FUNCTION en una base vacía.
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM pg_type t
                JOIN pg_namespace n ON n.oid = t.typnamespace
                WHERE n.nspname = 'cpat' AND t.typname = 't_transacciones'
            ) THEN
                CREATE TYPE cpat.t_transacciones AS (
                    codigo_institucion varchar(30),
                    nombre_institucion text,
                    estado_registro text,
                    validado_autoridad varchar(10),
                    validado_ctd varchar(10),
                    tipo_institucion varchar(50),
                    detalle_tipo_institucion varchar(50),
                    grupo_ltd varchar(50),
                    sigla varchar(20),
                    region varchar(200),
                    tipologia_subdere varchar(50),
                    id_registro int4,
                    codigo_registro varchar(30),
                    nombre_registro text,
                    vigencia_canal varchar(50),
                    canal_transaccional varchar(50),
                    enero varchar(50),
                    febrero varchar(50),
                    marzo varchar(50),
                    abril varchar(50),
                    mayo varchar(50),
                    junio varchar(50),
                    julio varchar(50),
                    agosto varchar(50),
                    septiembre varchar(50),
                    octubre varchar(50),
                    noviembre varchar(50),
                    diciembre varchar(50),
                    total varchar(50),
                    estado_transaccion_id int4,
                    estado_transaccion text,
                    clasificacion_bid varchar(10),
                    afecta_ltd varchar(10),
                    seguimiento_ltd text
                );
            END IF;
        END
        $$;
        """
    )


def upgrade():
    _asegurar_tipo()
    op.execute(
        """
CREATE OR REPLACE FUNCTION cpat.f_transacciones(_tipo_institucion integer, _id_institucion integer, _anio integer)
 RETURNS SETOF cpat.t_transacciones
 LANGUAGE plpgsql
 STABLE
 SET plan_cache_mode = force_custom_plan   -- plan por llamada: institución vs reporte general cambian mucho el volumen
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
$function$;
"""
    )
    op.execute("""
CREATE OR REPLACE FUNCTION public.f_transacciones_res(_tipo_institucion integer, _id_institucion integer, _anio integer)
 RETURNS SETOF cpat.t_transacciones
 LANGUAGE plpgsql
AS $function$
declare
    _sin_info varchar := 'Sin información';
    varReturn cpat.t_transacciones;
    _inssql varchar := '';
    _passql varchar := '';
    _regsql varchar := '';
    _rec RECORD;

    _validado_ctd boolean;
    _validado_autoridad boolean;
    _ultimo_inst_id integer := -1;

    cursor3 refcursor;
    _ressql varchar := '';
    _respuestas RECORD;
    _total integer;


    _tiene_error_sin_info boolean;
    _tiene_registros boolean;

    -- Parametros
        --   1 = Nivel central/Municipios (0/1)
        --   2 = id_institucion
        --   3 = año a consultar
    /* Ejemplo de como invocar la función */
    -- ejecucion por institucion
        --ejecucion nivel central
        -- select * from cpat.f_transacciones(0,0,2024);
        -- ejecucion municipal
        -- select * from cpat.f_transacciones(1,0,2024);
        -- ejecucion por institucion
        -- select * from cpat.f_transacciones(1,50,2024);
    /*
	CREATE TYPE cpat.t_transacciones AS (
		codigo_institucion varchar(30),
		nombre_institucion text,
		estado_registro text,
		validado_autoridad varchar(10),
		validado_ctd varchar(10),
		tipo_institucion varchar(50),
		detalle_tipo_institucion varchar(50),
		grupo_ltd varchar(50),
		sigla varchar(20),
		region varchar(200),
		tipologia_subdere varchar(50),
		id_registro int4,
		codigo_registro varchar(30),
		nombre_registro text,
		vigencia_canal varchar(50),
		canal_transaccional varchar(50),
		enero varchar(50),
		febrero varchar(50),
		marzo varchar(50),
		abril varchar(50),
		mayo varchar(50),
		junio varchar(50),
		julio varchar(50),
		agosto varchar(50),
		septiembre varchar(50),
		octubre varchar(50),
		noviembre varchar(50),
		diciembre varchar(50),
		total varchar(50),
		estado_transaccion_id int4,
		estado_transaccion text,
		clasificacion_bid varchar(10),
		afecta_ltd varchar(10),
		seguimiento_ltd text
	);
    */
begin
    SET datestyle='ISO, DMY';

    -- 1. Construcción de query dinámica para Instituciones
    --_inssql = 'select ii.id, ii.codigo, ii.descripcion, ii.tipo, ii.sigla, ii.grupo_ltd, ii.region, ii.tipologia_subdere from cpat.instituciones ii where';

    -- 1. Construcción de query de Instituciones incluyendo los cierres de forma nativa
    -- Al poner las funciones aquí, Postgres las ejecuta UNA SOLA VEZ por institución elegida.
    _inssql = 'select ii.id, ii.codigo, ii.descripcion, ii.tipo, ii.sigla, ii.grupo_ltd, ii.region, ii.tipologia_subdere,
			  ii.afecta_ley_21180, ii.seguimiento_ltd, ii.clasificacion_bid, ' ||
              'cpat.f_detecta_cierre(ii.id, 2) as cierre_ctd, ' ||
              'cpat.f_detecta_cierre(ii.id, 3) as cierre_autoridad ' ||
              'from cpat.instituciones ii where';

    if (_id_institucion > 0) then
        _inssql = _inssql || ' ii.id = ' || _id_institucion;
    else
        if(_tipo_institucion = 0) then -- Corregido parámetro de entrada
            _inssql = _inssql || ' LOWER(ii.tipo) not in (''mun'',''' || 'municipalidad' || ''')';
        else
            _inssql = _inssql || ' LOWER(ii.tipo) in (''mun'',''' || 'municipalidad' || ''')';
        end if;
    end if;

    -- 2. Construcción de query dinámica para Procedimientos
    IF (_id_institucion > 0) THEN
        -- CASO 1: Consulta por Institución específica
        _passql := $$
            select
                pa.id as id_registro, pa.codigo_procedimiento, pa.id_institucion as id_institucion,
                pa.nombre_proceso_administrativo, pa.estado as estado_registro,
                c.id as canal_id, c.canal, 'Vigente'::varchar as vigencia_canal
            from cpat.procedimiento_administrativo pa
            join cpat.respuestas r on pa.id = r.id_procedimiento and r.id_pregunta = 27
            join cpat.canales c on r.id_alternativa = c.id_respuesta
            where pa.estado in ('Pendiente','Completado')
                and pa.activo = true
                and pa.codigo_procedimiento is not null
                and pa.id_institucion = $$ || _id_institucion || $$
        $$;
    ELSE
        -- CASO 2: Reporte General Histórico para Administrador
        _passql := $$
            select
                t.codigo_procedimiento, t.oae as id_institucion, t.anio, t.canal as canal_id, c.canal, c.id_respuesta, c.id_pregunta,
                pa.id as id_registro, pa.nombre_proceso_administrativo, pa.estado as estado_registro,
                CASE
                    WHEN EXISTS (
                        SELECT 1 FROM cpat.respuestas r
                        WHERE r.id_procedimiento = pa.id
                        AND r.id_alternativa = c.id_respuesta
                        AND r.id_pregunta = c.id_pregunta::int
                    ) THEN 'Vigente'::varchar ELSE 'No vigente'::varchar
                END AS vigencia_canal
            from cpat.transacciones t
            join cpat.procedimiento_administrativo pa on t.id_procedimiento = pa.id
            join cpat.canales c on t.canal = c.id
            where
                pa.estado in ('Pendiente','Completado')
                and pa.activo = true
                and pa.codigo_procedimiento is not null
                and t.anio = $$ || _anio || $$ -- Corregido filtro de año externo
            group by
                t.codigo_procedimiento, t.oae, t.anio, t.canal, c.canal, c.id_respuesta, c.id_pregunta,
                pa.id, pa.nombre_proceso_administrativo, pa.estado
        $$;
    END IF;

    -- 3. Query Principal Unificada con CTEs
    _regsql := $$
        WITH p_instituciones AS (
            $$ || _inssql || $$
        ),
        p_procedimientos AS (
            $$ || _passql || $$
        )
        SELECT
            i.id as id_institucion, i.codigo as codigo_institucion, i.descripcion as nombre_institucion, i.tipo, i.sigla,
			i.grupo_ltd, i.region, i.tipologia_subdere, i.afecta_ley_21180, i.seguimiento_ltd, i.clasificacion_bid,
            i.cierre_ctd, i.cierre_autoridad, p.id_registro, p.codigo_procedimiento, p.nombre_proceso_administrativo,
			p.estado_registro, p.canal_id, p.canal, p.vigencia_canal
        FROM p_instituciones i
        JOIN p_procedimientos p ON i.id = p.id_institucion
        ORDER BY i.descripcion ASC, p.nombre_proceso_administrativo ASC
    $$;

    -- 4. Bucle e inyección del parámetro USING
    FOR _rec IN EXECUTE _regsql USING _sin_info LOOP

        -- Asignación estructurada de metadatos de institución y proceso
        varReturn.codigo_institucion    := _rec.codigo_institucion;
        varReturn.nombre_institucion    := _rec.nombre_institucion;
        varReturn.detalle_tipo_institucion := _rec.tipo;
        varReturn.grupo_ltd             := _rec.grupo_ltd;
        varReturn.region                := _rec.region;
        varReturn.sigla                 := _rec.sigla;
        varReturn.tipologia_subdere     := _rec.tipologia_subdere;
        varReturn.id_registro           := _rec.id_registro;
        varReturn.codigo_registro       := _rec.codigo_procedimiento;
        varReturn.nombre_registro       := _rec.nombre_proceso_administrativo;
        varReturn.estado_registro       := _rec.estado_registro;
        varReturn.canal_transaccional   := _rec.canal;
        varReturn.vigencia_canal        := _rec.vigencia_canal;
        varReturn.validado_ctd       := CASE WHEN _rec.cierre_ctd THEN 'Sí' ELSE NULL END;
        varReturn.validado_autoridad := CASE WHEN _rec.cierre_autoridad THEN 'Sí' ELSE NULL END;
		varReturn.clasificacion_bid := CASE WHEN _rec.clasificacion_bid THEN 'Sí' ELSE NULL END;

		varReturn.afecta_ltd := CASE _rec.afecta_ley_21180
								    WHEN '1' THEN 'Sí'
								    WHEN '0' THEN 'No'
								    ELSE NULL
								END;

		varReturn.seguimiento_ltd := CASE _rec.seguimiento_ltd
									    WHEN '0' THEN 'No'
									    WHEN '1' THEN 'Sí'
									    WHEN '2' THEN 'Sí, Seguimiento Corfo'
									    WHEN '3' THEN 'Sí, Seguimiento Hospitales'
									    WHEN '4' THEN 'Sí, Voluntario'
									    ELSE NULL
									END;

        -- Estado de transacciones histórico
        SELECT * FROM cpat.f_estado_transacciones(_rec.id_registro, _anio) INTO varReturn.estado_transaccion_id;
        varReturn.estado_transaccion := CASE varReturn.estado_transaccion_id
            WHEN 1 THEN 'No informa transacciones'
            WHEN 2 THEN 'Declara no tener información'
            WHEN 3 THEN 'Sin demanda'
            WHEN 4 THEN 'Informa transacciones'
            ELSE NULL
        END;

        -- CRÍTICO: LIMPIEZA DE VARIABLES MENSUALES (Evita arrastre de basura)
        varReturn.enero := NULL; varReturn.febrero := NULL; varReturn.marzo := NULL;
        varReturn.abril := NULL; varReturn.mayo := NULL; varReturn.junio := NULL;
        varReturn.julio := NULL; varReturn.agosto := NULL; varReturn.septiembre := NULL;
        varReturn.octubre := NULL; varReturn.noviembre := NULL; varReturn.diciembre := NULL;
        varReturn.total := NULL;

        -- Inicializamos los acumuladores por procedimiento
        -- _total := 0;
        _total := -1;
        _tiene_error_sin_info := false;
        _tiene_registros := false;

        FOR _respuestas IN
            SELECT t.mes, t.cantidad
            FROM cpat.transacciones t
            WHERE t.id_procedimiento = _rec.id_registro
              AND t.anio = _anio
              AND t.canal = _rec.canal_id
        LOOP
            _tiene_registros := true;

            -- Evaluamos la cantidad
            IF (_respuestas.cantidad < 0) THEN
                _tiene_error_sin_info := true;
            ELSE
                IF (_total = -1) THEN
                    _total := 0;
                END IF;
                _total := _total + _respuestas.cantidad;
            END IF;

            -- Mapeo directo al campo correspondiente
            CASE _respuestas.mes
                WHEN 1  THEN varReturn.enero      := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 2  THEN varReturn.febrero    := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 3  THEN varReturn.marzo      := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 4  THEN varReturn.abril      := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 5  THEN varReturn.mayo       := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 6  THEN varReturn.junio      := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 7  THEN varReturn.julio      := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 8  THEN varReturn.agosto     := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 9  THEN varReturn.septiembre := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 10 THEN varReturn.octubre    := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 11 THEN varReturn.noviembre  := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 12 THEN varReturn.diciembre  := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                ELSE NULL;
            END CASE;

            IF (_total = -1) THEN
                varReturn.total := _sin_info;
            ELSE
                varReturn.total := _total;
            END IF;

        END LOOP;

        RETURN NEXT varReturn;
    END LOOP;

EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'Error grave f_transacciones: %', SQLERRM;
    RETURN NEXT varReturn;
END;
$function$;
""")


def downgrade():
    # restaura la definición original (CREATE OR REPLACE también elimina el SET de la nueva)
    op.execute(
        """
CREATE OR REPLACE FUNCTION cpat.f_transacciones(_tipo_institucion integer, _id_institucion integer, _anio integer)
 RETURNS SETOF cpat.t_transacciones
 LANGUAGE plpgsql
AS $function$
declare
    _sin_info varchar := 'Sin información';
    varReturn cpat.t_transacciones;
    _inssql varchar := '';
    _passql varchar := '';
    _regsql varchar := '';
    _rec RECORD;

    _validado_ctd boolean;
    _validado_autoridad boolean;
    _ultimo_inst_id integer := -1;

    cursor3 refcursor;
    _ressql varchar := '';
    _respuestas RECORD;
    _total integer;


    _tiene_error_sin_info boolean;
    _tiene_registros boolean;

    -- Parametros
        --   1 = Nivel central/Municipios (0/1)
        --   2 = id_institucion
        --   3 = año a consultar
    /* Ejemplo de como invocar la función */
    -- ejecucion por institucion
        --ejecucion nivel central
        -- select * from cpat.f_transacciones(0,0,2024);
        -- ejecucion municipal
        -- select * from cpat.f_transacciones(1,0,2024);
        -- ejecucion por institucion
        -- select * from cpat.f_transacciones(1,50,2024);
    /*
	CREATE TYPE cpat.t_transacciones AS (
		codigo_institucion varchar(30),
		nombre_institucion text,
		estado_registro text,
		validado_autoridad varchar(10),
		validado_ctd varchar(10),
		tipo_institucion varchar(50),
		detalle_tipo_institucion varchar(50),
		grupo_ltd varchar(50),
		sigla varchar(20),
		region varchar(200),
		tipologia_subdere varchar(50),
		id_registro int4,
		codigo_registro varchar(30),
		nombre_registro text,
		vigencia_canal varchar(50),
		canal_transaccional varchar(50),
		enero varchar(50),
		febrero varchar(50),
		marzo varchar(50),
		abril varchar(50),
		mayo varchar(50),
		junio varchar(50),
		julio varchar(50),
		agosto varchar(50),
		septiembre varchar(50),
		octubre varchar(50),
		noviembre varchar(50),
		diciembre varchar(50),
		total varchar(50),
		estado_transaccion_id int4,
		estado_transaccion text,
		clasificacion_bid varchar(10),
		afecta_ltd varchar(10),
		seguimiento_ltd text
	);
    */
begin
    SET datestyle='ISO, DMY';

    -- 1. Construcción de query dinámica para Instituciones
    --_inssql = 'select ii.id, ii.codigo, ii.descripcion, ii.tipo, ii.sigla, ii.grupo_ltd, ii.region, ii.tipologia_subdere from cpat.instituciones ii where';

    -- 1. Construcción de query de Instituciones incluyendo los cierres de forma nativa
    -- Al poner las funciones aquí, Postgres las ejecuta UNA SOLA VEZ por institución elegida.
    _inssql = 'select ii.id, ii.codigo, ii.descripcion, ii.tipo, ii.sigla, ii.grupo_ltd, ii.region, ii.tipologia_subdere,
			  ii.afecta_ley_21180, ii.seguimiento_ltd, ii.clasificacion_bid, ' ||
              'cpat.f_detecta_cierre(ii.id, 2) as cierre_ctd, ' ||
              'cpat.f_detecta_cierre(ii.id, 3) as cierre_autoridad ' ||
              'from cpat.instituciones ii where';

    if (_id_institucion > 0) then
        _inssql = _inssql || ' ii.id = ' || _id_institucion;
    else
        if(_tipo_institucion = 0) then -- Corregido parámetro de entrada
            _inssql = _inssql || ' LOWER(ii.tipo) not in (''mun'',''' || 'municipalidad' || ''')';
        else
            _inssql = _inssql || ' LOWER(ii.tipo) in (''mun'',''' || 'municipalidad' || ''')';
        end if;
    end if;

    -- 2. Construcción de query dinámica para Procedimientos
    IF (_id_institucion > 0) THEN
        -- CASO 1: Consulta por Institución específica
        _passql := $$
            select
                pa.id as id_registro, pa.codigo_procedimiento, pa.id_institucion as id_institucion,
                pa.nombre_proceso_administrativo, pa.estado as estado_registro,
                c.id as canal_id, c.canal, 'Vigente'::varchar as vigencia_canal
            from cpat.procedimiento_administrativo pa
            join cpat.respuestas r on pa.id = r.id_procedimiento and r.id_pregunta = 27
            join cpat.canales c on r.id_alternativa = c.id_respuesta
            where pa.estado in ('Pendiente','Completado')
                and pa.activo = true
                and pa.codigo_procedimiento is not null
                and pa.id_institucion = $$ || _id_institucion || $$
        $$;
    ELSE
        -- CASO 2: Reporte General Histórico para Administrador
        _passql := $$
            select
                t.codigo_procedimiento, t.oae as id_institucion, t.anio, t.canal as canal_id, c.canal, c.id_respuesta, c.id_pregunta,
                pa.id as id_registro, pa.nombre_proceso_administrativo, pa.estado as estado_registro,
                CASE
                    WHEN EXISTS (
                        SELECT 1 FROM cpat.respuestas r
                        WHERE r.id_procedimiento = pa.id
                        AND r.id_alternativa = c.id_respuesta
                        AND r.id_pregunta = c.id_pregunta::int
                    ) THEN 'Vigente'::varchar ELSE 'No vigente'::varchar
                END AS vigencia_canal
            from cpat.transacciones t
            join cpat.procedimiento_administrativo pa on t.id_procedimiento = pa.id
            join cpat.canales c on t.canal = c.id
            where
                pa.estado in ('Pendiente','Completado')
                and pa.activo = true
                and pa.codigo_procedimiento is not null
                and t.anio = $$ || _anio || $$ -- Corregido filtro de año externo
            group by
                t.codigo_procedimiento, t.oae, t.anio, t.canal, c.canal, c.id_respuesta, c.id_pregunta,
                pa.id, pa.nombre_proceso_administrativo, pa.estado
        $$;
    END IF;

    -- 3. Query Principal Unificada con CTEs
    _regsql := $$
        WITH p_instituciones AS (
            $$ || _inssql || $$
        ),
        p_procedimientos AS (
            $$ || _passql || $$
        )
        SELECT
            i.id as id_institucion, i.codigo as codigo_institucion, i.descripcion as nombre_institucion, i.tipo, i.sigla,
			i.grupo_ltd, i.region, i.tipologia_subdere, i.afecta_ley_21180, i.seguimiento_ltd, i.clasificacion_bid,
            i.cierre_ctd, i.cierre_autoridad, p.id_registro, p.codigo_procedimiento, p.nombre_proceso_administrativo,
			p.estado_registro, p.canal_id, p.canal, p.vigencia_canal
        FROM p_instituciones i
        JOIN p_procedimientos p ON i.id = p.id_institucion
        ORDER BY i.descripcion ASC, p.nombre_proceso_administrativo ASC
    $$;

    -- 4. Bucle e inyección del parámetro USING
    FOR _rec IN EXECUTE _regsql USING _sin_info LOOP

        -- Asignación estructurada de metadatos de institución y proceso
        varReturn.codigo_institucion    := _rec.codigo_institucion;
        varReturn.nombre_institucion    := _rec.nombre_institucion;
        varReturn.detalle_tipo_institucion := _rec.tipo;
        varReturn.grupo_ltd             := _rec.grupo_ltd;
        varReturn.region                := _rec.region;
        varReturn.sigla                 := _rec.sigla;
        varReturn.tipologia_subdere     := _rec.tipologia_subdere;
        varReturn.id_registro           := _rec.id_registro;
        varReturn.codigo_registro       := _rec.codigo_procedimiento;
        varReturn.nombre_registro       := _rec.nombre_proceso_administrativo;
        varReturn.estado_registro       := _rec.estado_registro;
        varReturn.canal_transaccional   := _rec.canal;
        varReturn.vigencia_canal        := _rec.vigencia_canal;
        varReturn.validado_ctd       := CASE WHEN _rec.cierre_ctd THEN 'Sí' ELSE NULL END;
        varReturn.validado_autoridad := CASE WHEN _rec.cierre_autoridad THEN 'Sí' ELSE NULL END;
		varReturn.clasificacion_bid := CASE WHEN _rec.clasificacion_bid THEN 'Sí' ELSE NULL END;

		varReturn.afecta_ltd := CASE _rec.afecta_ley_21180
								    WHEN '1' THEN 'Sí'
								    WHEN '0' THEN 'No'
								    ELSE NULL
								END;

		varReturn.seguimiento_ltd := CASE _rec.seguimiento_ltd
									    WHEN '0' THEN 'No'
									    WHEN '1' THEN 'Sí'
									    WHEN '2' THEN 'Sí, Seguimiento Corfo'
									    WHEN '3' THEN 'Sí, Seguimiento Hospitales'
									    WHEN '4' THEN 'Sí, Voluntario'
									    ELSE NULL
									END;

        -- Estado de transacciones histórico
        SELECT * FROM cpat.f_estado_transacciones(_rec.id_registro, _anio) INTO varReturn.estado_transaccion_id;
        varReturn.estado_transaccion := CASE varReturn.estado_transaccion_id
            WHEN 1 THEN 'No informa transacciones'
            WHEN 2 THEN 'Declara no tener información'
            WHEN 3 THEN 'Sin demanda'
            WHEN 4 THEN 'Informa transacciones'
            ELSE NULL
        END;

        -- CRÍTICO: LIMPIEZA DE VARIABLES MENSUALES (Evita arrastre de basura)
        varReturn.enero := NULL; varReturn.febrero := NULL; varReturn.marzo := NULL;
        varReturn.abril := NULL; varReturn.mayo := NULL; varReturn.junio := NULL;
        varReturn.julio := NULL; varReturn.agosto := NULL; varReturn.septiembre := NULL;
        varReturn.octubre := NULL; varReturn.noviembre := NULL; varReturn.diciembre := NULL;
        varReturn.total := NULL;

        -- Inicializamos los acumuladores por procedimiento
        -- _total := 0;
        _total := -1;
        _tiene_error_sin_info := false;
        _tiene_registros := false;

        FOR _respuestas IN
            SELECT t.mes, t.cantidad
            FROM cpat.transacciones t
            WHERE t.id_procedimiento = _rec.id_registro
              AND t.anio = _anio
              AND t.canal = _rec.canal_id
        LOOP
            _tiene_registros := true;

            -- Evaluamos la cantidad
            IF (_respuestas.cantidad < 0) THEN
                _tiene_error_sin_info := true;
            ELSE
                IF (_total = -1) THEN
                    _total := 0;
                END IF;
                _total := _total + _respuestas.cantidad;
            END IF;

            -- Mapeo directo al campo correspondiente
            CASE _respuestas.mes
                WHEN 1  THEN varReturn.enero      := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 2  THEN varReturn.febrero    := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 3  THEN varReturn.marzo      := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 4  THEN varReturn.abril      := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 5  THEN varReturn.mayo       := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 6  THEN varReturn.junio      := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 7  THEN varReturn.julio      := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 8  THEN varReturn.agosto     := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 9  THEN varReturn.septiembre := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 10 THEN varReturn.octubre    := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 11 THEN varReturn.noviembre  := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 12 THEN varReturn.diciembre  := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                ELSE NULL;
            END CASE;

            IF (_total = -1) THEN
                varReturn.total := _sin_info;
            ELSE
                varReturn.total := _total;
            END IF;

        END LOOP;

        RETURN NEXT varReturn;
    END LOOP;

EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'Error grave f_transacciones: %', SQLERRM;
    RETURN NEXT varReturn;
END;
$function$;
"""
    )
    op.execute(""" DROP FUNCTION public.f_transacciones_res(int4, int4, int4);""")
