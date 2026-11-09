"""optimiza f_estado_notificaciones

Revision ID: 20d3d40583f4
Revises: 0da4ef252a97
Create Date: 2026-11-05 12:22:00.983470

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "20d3d40583f4"
down_revision = "0da4ef252a97"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE OR REPLACE FUNCTION cpat.f_estado_notificaciones(id_procedimiento integer)
        RETURNS integer
        LANGUAGE sql STABLE
        AS $function$
            /* Ejemplo: select cpat.f_estado_notificaciones(11179); */
            -- 404: el procedimiento no existe
            -- 1:   notifica (35 = 126) y usa algún medio físico (131, 201, 202) en alguna etapa => "Medios físicos"
            -- 0:   respondió la 35 con una alternativa distinta de 126 (no notifica)          => sin estado
            -- 2:   cualquier otro caso, incluso sin respuestas                                => "Medios electrónicos"
            SELECT CASE
                    WHEN NOT EXISTS (SELECT 1 FROM cpat.procedimiento_administrativo pa
                                    WHERE pa.id = $1)                                       THEN 404
                    WHEN bool_or(r.id_pregunta = 35 AND r.id_alternativa = 126)
                    AND bool_or(r.id_alternativa IN (131,201,202))                           THEN 1
                    WHEN bool_or(r.id_pregunta = 35 AND r.id_alternativa IS DISTINCT FROM 126) THEN 0
                    ELSE 2
                END
            FROM cpat.respuestas r
            WHERE r.id_procedimiento = $1
            AND r.id_pregunta IN (35,37,73,74);
        $function$;
    """)
    op.execute("""
        CREATE OR REPLACE FUNCTION public.f_estado_notificaciones_res(id_procedimiento integer)
        RETURNS integer
        LANGUAGE plpgsql
        AS $function$
        declare
            _procedimiento RECORD;
            _respuestas RECORD;
            _itsql varchar := '';
            _result integer := 2;
            _evalua integer := 0;
            cursor1 refcursor;
        
            /* Ejemplo de como invocar la función */
            -- select * from cpat.f_estado_notificaciones(11179)
        begin
            SET datestyle='ISO, DMY';
        
            select * from cpat.procedimiento_administrativo where id = id_procedimiento 
            into _procedimiento;

            if _procedimiento.id > 0 then

                _itsql = 'select * from cpat.respuestas r where id_pregunta in (35,37,73,74) and r.id_procedimiento = ' || _procedimiento.id || ' order by id_pregunta';

                open cursor1 for execute _itsql;
                fetch cursor1 into _respuestas;
                while found loop

                    if (_respuestas.id_pregunta = 35) then
                        if (_respuestas.id_alternativa = 126) then
                            _evalua := 1;
                        else
                            _result := 0;
                        end if;
                    end if;

                    if (_evalua = 1) then
                        if (_respuestas.id_alternativa in (131,201,202)) then
                            _result := 1;
                        end if;
                    end if;

                fetch cursor1 into _respuestas;
                end loop;
                close cursor1;
            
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
                RAISE NOTICE 'Error inesperado en cpat.f_estado_notificaciones para ID %: SQLSTATE % - %', id_procedimiento, SQLSTATE, SQLERRM;
                RETURN 500;
        END;
        $function$;
    """)


def downgrade():
    op.execute("""DROP FUNCTION public.f_estado_notificaciones_res(int4);""")
    op.execute("""
        CREATE OR REPLACE FUNCTION cpat.f_estado_notificaciones(id_procedimiento integer)
        RETURNS integer
        LANGUAGE plpgsql
        AS $function$
        declare
            _procedimiento RECORD;
            _respuestas RECORD;
            _itsql varchar := '';
            _result integer := 2;
            _evalua integer := 0;
            cursor1 refcursor;
        
            /* Ejemplo de como invocar la función */
            -- select * from cpat.f_estado_notificaciones(11179)
        begin
            SET datestyle='ISO, DMY';
        
            select * from cpat.procedimiento_administrativo where id = id_procedimiento 
            into _procedimiento;

            if _procedimiento.id > 0 then

                _itsql = 'select * from cpat.respuestas r where id_pregunta in (35,37,73,74) and r.id_procedimiento = ' || _procedimiento.id || ' order by id_pregunta';

                open cursor1 for execute _itsql;
                fetch cursor1 into _respuestas;
                while found loop

                    if (_respuestas.id_pregunta = 35) then
                        if (_respuestas.id_alternativa = 126) then
                            _evalua := 1;
                        else
                            _result := 0;
                        end if;
                    end if;

                    if (_evalua = 1) then
                        if (_respuestas.id_alternativa in (131,201,202)) then
                            _result := 1;
                        end if;
                    end if;

                fetch cursor1 into _respuestas;
                end loop;
                close cursor1;
            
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
                RAISE NOTICE 'Error inesperado en cpat.f_estado_notificaciones para ID %: SQLSTATE % - %', id_procedimiento, SQLSTATE, SQLERRM;
                RETURN 500;
        END;
        $function$;
    """)
