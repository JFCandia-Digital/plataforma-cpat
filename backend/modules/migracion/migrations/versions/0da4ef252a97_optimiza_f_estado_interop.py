"""optimiza f_estado_interop

Reemplaza cpat.f_estado_interop. En cert y staging la función ya existía por el
volcado; Alembic no la creaba, así que una base vacía no la tiene. El DROP usa
IF EXISTS: en una base nueva no hay nada que borrar y el CREATE la deja lista.
En cert y staging el DROP sigue quitando la versión anterior.

Revision ID: 0da4ef252a97
Revises: 27b485f07236
Create Date: 2026-11-05 11:55:15.106124

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "0da4ef252a97"
down_revision = "27b485f07236"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""DROP FUNCTION IF EXISTS cpat.f_estado_interop(int4);""")
    op.execute("""
    CREATE OR REPLACE FUNCTION cpat.f_estado_interop(id_procedimiento integer)
    RETURNS integer
    LANGUAGE sql STABLE
    AS $function$
        /* Ejemplo: select cpat.f_estado_interop(11); */
        WITH pa AS (
            SELECT p.id, p.activo
            FROM cpat.procedimiento_administrativo p
            WHERE p.id = $1
        ),
        -- pregunta 43: medio por documento (indice), última respuesta
        docs AS (
            SELECT DISTINCT ON (r.indice) r.indice, r.id_alternativa AS medio
            FROM cpat.respuestas r
            WHERE r.id_procedimiento = $1 AND r.id_pregunta = 43
            ORDER BY r.indice, r.fecha_creacion DESC, r.id DESC
        ),
        -- pregunta 91: medio de interoperabilidad por documento, última respuesta
        int91 AS (
            SELECT DISTINCT ON (r.indice) r.indice, r.id_alternativa AS medio_interop
            FROM cpat.respuestas r
            WHERE r.id_procedimiento = $1 AND r.id_pregunta = 91
            ORDER BY r.indice, r.fecha_creacion DESC, r.id DESC
        ),
        cnt AS (
            SELECT count(*)                                                      AS total,
                count(*) FILTER (WHERE d.medio = 145)                         AS n_interop,
                count(*) FILTER (WHERE d.medio = 145 AND i.medio_interop = 213) AS n_rie,
                count(*) FILTER (WHERE d.medio = 145 AND i.medio_interop = 214) AS n_elec
            FROM docs d
            LEFT JOIN int91 i ON i.indice = d.indice
            WHERE (SELECT activo FROM pa)
            -- pregunta 42 (última respuesta) = 140 "Sí"
            AND (SELECT r.id_alternativa
                    FROM cpat.respuestas r
                    WHERE r.id_procedimiento = $1 AND r.id_pregunta = 42
                    ORDER BY r.fecha_creacion DESC, r.id DESC
                    LIMIT 1) = 140
        )
        SELECT CASE
                WHEN NOT EXISTS (SELECT 1 FROM pa)                        THEN 404
                WHEN total > 0 AND total = n_rie                          THEN 4  -- Interopera a través de la RIE
                WHEN total > 0 AND n_elec > 0 AND total = n_interop       THEN 3  -- Interopera electrónicamente
                WHEN total > 0 AND n_interop > 0 AND total > n_interop    THEN 2  -- Interoperabilidad parcial
                ELSE 1                                                             -- No interopera
            END
        FROM cnt;
    $function$;
    """)
    op.execute("""
        CREATE OR REPLACE FUNCTION public.f_estado_interop_res(id_procedimiento integer)
        RETURNS integer
        LANGUAGE plpgsql
        AS $function$
        declare
            _procedimiento RECORD;
            _documento RECORD;
        
            _inssql varchar := '';
            _itsql varchar := '';
            _result integer := 0;
            _total_documentos integer := 0;
            _interop integer := 0;
            _no_interop integer := 0;
            _total_rie integer := 0;
            _total_elec integer := 0;
            cursor1 refcursor;
        
            -- select * from cpat.procedimiento_administrativo where codigo_procedimiento = 'PT-SUB00063-00018'

            /* Ejemplo de como invocar la función */
            -- select * from cpat.f_estado_interop(11)
        begin
            SET datestyle='ISO, DMY';
        
            select pa.*,
                (select r.id_alternativa from cpat.respuestas r where r.id_procedimiento = pa.id and r.id_pregunta = 42 limit 1) as id_alternativa
            from cpat.procedimiento_administrativo pa where id = id_procedimiento into _procedimiento;

            if _procedimiento.id > 0 then

                _itsql = 'select 
                            r.id_procedimiento as id_registro, r.indice,
                            (select r1.id_alternativa from cpat.respuestas r1  where r1.id_pregunta  = 42 and r.id_procedimiento = r1.id_procedimiento  order by fecha_creacion desc limit 1) as datos_id,
                            (select r2.id_alternativa from cpat.respuestas r2 where r2.id_pregunta  = 43 and r.id_procedimiento = r2.id_procedimiento  and r.indice = r2.indice  order by fecha_creacion desc limit 1) as medios_id,
                            (select r10.id_alternativa from cpat.respuestas r10 where r10.id_pregunta = 91 and r.id_procedimiento = r10.id_procedimiento and r.indice = r10.indice order by fecha_creacion desc limit 1) as medio_interop_id    
                        from cpat.respuestas r 
                        left join cpat.procedimiento_administrativo pa on r.id_procedimiento = pa.id
                        left join cpat.instituciones ic on pa.id_institucion = ic.id 
                        where 
                            (select r1.id_alternativa from cpat.respuestas r1  where r1.id_pregunta  = 42 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) = 140
                            and pa.activo = true  
                            and r.id_procedimiento = ' || _procedimiento.id ||'
                            and r.id_pregunta in (43)
                        group by r.id_procedimiento, r.indice order by r.id_procedimiento, r.indice;';

                --RAISE NOTICE 'sql: %', _itsql;

                _total_documentos := 0;

                open cursor1 for execute _itsql;
                fetch cursor1 into _documento;
                while found loop
                    _total_documentos = (_total_documentos + 1);
                    -- 140  Sí
                    if _documento.datos_id = 140 then

                        if (_documento.medios_id = 145) then
                            _interop := (_interop + 1);
                            if (_documento.medio_interop_id = 213) then
                                -- Interopera electrónicamente a través de la RIE
                                _total_rie := (_total_rie + 1);
                            end if;
                            if (_documento.medio_interop_id = 214) then
                                -- Interopera electrónicamente
                                _total_elec := (_total_elec + 1);
                            end if;
                        end if;

                    else
                        _no_interop := (_no_interop + 1);
                    end if; 

                fetch cursor1 into _documento;
                end loop;
                close cursor1;

            
                --RAISE NOTICE '_total_documentos %.', _total_documentos;
                --RAISE NOTICE '_interop %.', _interop;
                --RAISE NOTICE '_total_rie %.', _total_rie;
                --RAISE NOTICE '_no_interop %.', _no_interop;
                --RAISE NOTICE '_total_elec %.', _total_elec;

                case 
                    -- Interopera electrónicamente a través de la RIE
                    when (_total_documentos > 0) and (_total_documentos = _total_rie) then _result := 4;
                    -- Interopera electrónicamente
                    when (_total_documentos > 0) and (_total_elec > 0) and (_total_documentos = _interop) then _result := 3;
                    -- Interoperabilidad electrónica parcial
                    when (_total_documentos > 0) and (_interop > 0) and (_total_documentos > _interop) then _result := 2;
                    -- No interopera electrónicamente
                    --when (_total_documentos > 0) and (_total_documentos = _no_interop) then _result := 1;
                    else _result := 1;
                end case;
            
                return _result;

            else
                return 404;
            end if;

        exception
            WHEN NO_DATA_FOUND THEN
                RAISE NOTICE 'Error: No se encontraron datos para el procedimiento ID %.', id_procedimiento;
                RETURN 404; -- O el código de error que prefieras
            WHEN TOO_MANY_ROWS THEN
                RAISE NOTICE 'Error: Se encontró más de un registro para el procedimiento ID % en f_nomina_diagnostico.', id_procedimiento;
                RETURN 500;
            WHEN OTHERS THEN
                -- Captura cualquier otro error no especificado
                RAISE NOTICE 'Error inesperado en cpat.f_estado_interop para ID %: SQLSTATE % - %', id_procedimiento, SQLSTATE, SQLERRM;
                RETURN 500;
        END;
        $function$;
    """)


def downgrade():
    op.execute("""DROP FUNCTION cpat.f_estado_interop(int4);""")
    op.execute("""DROP FUNCTION public.f_estado_interop_res(int4);""")
    op.execute("""
        CREATE OR REPLACE FUNCTION cpat.f_estado_interop(id_procedimiento integer)
        RETURNS integer
        LANGUAGE plpgsql
        AS $function$
        declare
            _procedimiento RECORD;
            _documento RECORD;
        
            _inssql varchar := '';
            _itsql varchar := '';
            _result integer := 0;
            _total_documentos integer := 0;
            _interop integer := 0;
            _no_interop integer := 0;
            _total_rie integer := 0;
            _total_elec integer := 0;
            cursor1 refcursor;
        
            -- select * from cpat.procedimiento_administrativo where codigo_procedimiento = 'PT-SUB00063-00018'

            /* Ejemplo de como invocar la función */
            -- select * from cpat.f_estado_interop(11)
        begin
            SET datestyle='ISO, DMY';
        
            select pa.*,
                (select r.id_alternativa from cpat.respuestas r where r.id_procedimiento = pa.id and r.id_pregunta = 42 limit 1) as id_alternativa
            from cpat.procedimiento_administrativo pa where id = id_procedimiento into _procedimiento;

            if _procedimiento.id > 0 then

                _itsql = 'select 
                            r.id_procedimiento as id_registro, r.indice,
                            (select r1.id_alternativa from cpat.respuestas r1  where r1.id_pregunta  = 42 and r.id_procedimiento = r1.id_procedimiento  order by fecha_creacion desc limit 1) as datos_id,
                            (select r2.id_alternativa from cpat.respuestas r2 where r2.id_pregunta  = 43 and r.id_procedimiento = r2.id_procedimiento  and r.indice = r2.indice  order by fecha_creacion desc limit 1) as medios_id,
                            (select r10.id_alternativa from cpat.respuestas r10 where r10.id_pregunta = 91 and r.id_procedimiento = r10.id_procedimiento and r.indice = r10.indice order by fecha_creacion desc limit 1) as medio_interop_id    
                        from cpat.respuestas r 
                        left join cpat.procedimiento_administrativo pa on r.id_procedimiento = pa.id
                        left join cpat.instituciones ic on pa.id_institucion = ic.id 
                        where 
                            (select r1.id_alternativa from cpat.respuestas r1  where r1.id_pregunta  = 42 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) = 140
                            and pa.activo = true  
                            and r.id_procedimiento = ' || _procedimiento.id ||'
                            and r.id_pregunta in (43)
                        group by r.id_procedimiento, r.indice order by r.id_procedimiento, r.indice;';

                --RAISE NOTICE 'sql: %', _itsql;

                _total_documentos := 0;

                open cursor1 for execute _itsql;
                fetch cursor1 into _documento;
                while found loop
                    _total_documentos = (_total_documentos + 1);
                    -- 140  Sí
                    if _documento.datos_id = 140 then

                        if (_documento.medios_id = 145) then
                            _interop := (_interop + 1);
                            if (_documento.medio_interop_id = 213) then
                                -- Interopera electrónicamente a través de la RIE
                                _total_rie := (_total_rie + 1);
                            end if;
                            if (_documento.medio_interop_id = 214) then
                                -- Interopera electrónicamente
                                _total_elec := (_total_elec + 1);
                            end if;
                        end if;

                    else
                        _no_interop := (_no_interop + 1);
                    end if; 

                fetch cursor1 into _documento;
                end loop;
                close cursor1;

            
                --RAISE NOTICE '_total_documentos %.', _total_documentos;
                --RAISE NOTICE '_interop %.', _interop;
                --RAISE NOTICE '_total_rie %.', _total_rie;
                --RAISE NOTICE '_no_interop %.', _no_interop;
                --RAISE NOTICE '_total_elec %.', _total_elec;

                case 
                    -- Interopera electrónicamente a través de la RIE
                    when (_total_documentos > 0) and (_total_documentos = _total_rie) then _result := 4;
                    -- Interopera electrónicamente
                    when (_total_documentos > 0) and (_total_elec > 0) and (_total_documentos = _interop) then _result := 3;
                    -- Interoperabilidad electrónica parcial
                    when (_total_documentos > 0) and (_interop > 0) and (_total_documentos > _interop) then _result := 2;
                    -- No interopera electrónicamente
                    --when (_total_documentos > 0) and (_total_documentos = _no_interop) then _result := 1;
                    else _result := 1;
                end case;
            
                return _result;

            else
                return 404;
            end if;

        exception
            WHEN NO_DATA_FOUND THEN
                RAISE NOTICE 'Error: No se encontraron datos para el procedimiento ID %.', id_procedimiento;
                RETURN 404; -- O el código de error que prefieras
            WHEN TOO_MANY_ROWS THEN
                RAISE NOTICE 'Error: Se encontró más de un registro para el procedimiento ID % en f_nomina_diagnostico.', id_procedimiento;
                RETURN 500;
            WHEN OTHERS THEN
                -- Captura cualquier otro error no especificado
                RAISE NOTICE 'Error inesperado en cpat.f_estado_interop para ID %: SQLSTATE % - %', id_procedimiento, SQLSTATE, SQLERRM;
                RETURN 500;
        END;
        $function$;
    """)
