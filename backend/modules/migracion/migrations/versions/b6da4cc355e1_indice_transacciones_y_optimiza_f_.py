"""indice transacciones y optimiza f_estado_transacciones

- Crea un índice en cpat.transacciones por (id_procedimiento, anio, canal): hoy cada
  búsqueda por procedimiento recorre la tabla completa.
- Reemplaza cpat.f_estado_transacciones por una versión SQL sin cursores ni EXECUTE.

Revision ID: b6da4cc355e1
Revises: 2ebf995827a9
Create Date: 2026-11-05 14:45:40.044443

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "b6da4cc355e1"
down_revision = "2ebf995827a9"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        """
CREATE INDEX IF NOT EXISTS transacciones_proc_anio_idx
    ON cpat.transacciones (id_procedimiento, anio, canal) INCLUDE (cantidad, mes);
"""
    )
    op.execute(
        """
CREATE OR REPLACE FUNCTION cpat.f_estado_transacciones(_id_procedimiento integer, _anio integer)
 RETURNS integer
 LANGUAGE sql
 STABLE
AS $function$
    /* Ejemplo: select cpat.f_estado_transacciones(62900, 2024); */
    -- 1 No informa transacciones | 2 Declara no tener información | 3 Sin demanda
    -- 4 Informa transacciones    | 404 procedimiento inexistente
    SELECT CASE
             WHEN NOT EXISTS (SELECT 1 FROM cpat.procedimiento_administrativo pa
                               WHERE pa.id = $1) THEN 404
             WHEN bool_or(t.cantidad > 0)        THEN 4
             WHEN bool_or(t.cantidad = 0)        THEN 3
             WHEN bool_or(t.cantidad < 0)        THEN 2
             ELSE 1
           END
      FROM cpat.transacciones t
     WHERE t.id_procedimiento = $1
       AND t.anio = $2;
$function$;
"""
    )
    op.execute("""
CREATE OR REPLACE FUNCTION public.f_estado_transacciones_res(_id_procedimiento integer, _anio integer)
 RETURNS integer
 LANGUAGE plpgsql
AS $function$
declare
    _procedimiento RECORD;
    _cantidad RECORD;
    _itsql varchar := '';
    _result integer := 1;
    cursor1 refcursor;
 
    /* Ejemplo de como invocar la función */
    -- select * from cpat.f_estado_transacciones(62900,2024)
begin
    SET datestyle='ISO, DMY';
 
    select pa.*,
        (select r.id_alternativa from cpat.respuestas r where r.id_procedimiento = pa.id and r.id_pregunta = 42 limit 1) as id_alternativa
    from cpat.procedimiento_administrativo pa where id = _id_procedimiento into _procedimiento;

    if _procedimiento.id > 0 then

        _itsql = 'select anio, cantidad from cpat.transacciones t where t.id_procedimiento = ' || _procedimiento.id || ' and anio = ' || _anio;

		--RAISE NOTICE '_itsql %', _itsql;

        open cursor1 for execute _itsql;
        fetch cursor1 into _cantidad;
        while found loop

			-- 1 'No informa transacciones';
			-- 2 'Declara no tener información';
			-- 3 'Sin demanda';
			-- 4 'Informa transacciones';
			if (_cantidad.cantidad < 0) and (_result = 1) then
				-- Declara no tener información
				_result := 2;
			elsif (_cantidad.cantidad = 0) and (_result in (1,2)) THEN
				-- Sin demanda
				_result := 3;
			elsif _cantidad.cantidad > 0 THEN
				-- Informa transacciones
				_result := 4;
			end if;

        fetch cursor1 into _cantidad;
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
        RAISE NOTICE 'Error inesperado en cpat.f_estado_transacciones para ID %: SQLSTATE % - %', id_procedimiento, SQLSTATE, SQLERRM;
        RETURN 500;
END;
$function$;
    """)


def downgrade():
    # restaura la definición original
    op.execute(
        """
CREATE OR REPLACE FUNCTION cpat.f_estado_transacciones(_id_procedimiento integer, _anio integer)
 RETURNS integer
 LANGUAGE plpgsql
AS $function$
declare
    _procedimiento RECORD;
    _cantidad RECORD;
    _itsql varchar := '';
    _result integer := 1;
    cursor1 refcursor;

    /* Ejemplo de como invocar la función */
    -- select * from cpat.f_estado_transacciones(62900,2024)
begin
    SET datestyle='ISO, DMY';

    select pa.*,
        (select r.id_alternativa from cpat.respuestas r where r.id_procedimiento = pa.id and r.id_pregunta = 42 limit 1) as id_alternativa
    from cpat.procedimiento_administrativo pa where id = _id_procedimiento into _procedimiento;

    if _procedimiento.id > 0 then

        _itsql = 'select anio, cantidad from cpat.transacciones t where t.id_procedimiento = ' || _procedimiento.id || ' and anio = ' || _anio;

		--RAISE NOTICE '_itsql %', _itsql;

        open cursor1 for execute _itsql;
        fetch cursor1 into _cantidad;
        while found loop

			-- 1 'No informa transacciones';
			-- 2 'Declara no tener información';
			-- 3 'Sin demanda';
			-- 4 'Informa transacciones';
			if (_cantidad.cantidad < 0) and (_result = 1) then
				-- Declara no tener información
				_result := 2;
			elsif (_cantidad.cantidad = 0) and (_result in (1,2)) THEN
				-- Sin demanda
				_result := 3;
			elsif _cantidad.cantidad > 0 THEN
				-- Informa transacciones
				_result := 4;
			end if;

        fetch cursor1 into _cantidad;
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
        RAISE NOTICE 'Error inesperado en cpat.f_estado_transacciones para ID %: SQLSTATE % - %', id_procedimiento, SQLSTATE, SQLERRM;
        RETURN 500;
END;
$function$;
"""
    )
    op.execute("""DROP INDEX IF EXISTS cpat.transacciones_proc_anio_idx;""")
    op.execute("""DROP FUNCTION public.f_estado_transacciones_res(int4, int4);""")
