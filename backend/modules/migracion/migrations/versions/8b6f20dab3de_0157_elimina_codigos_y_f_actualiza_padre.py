"""0157_elimina public.codigos y public.f_actualiza_padre

public.codigos (53 409 filas en una base restaurada desde un volcado antiguo) era
una carga única de códigos del Codificador. Ningún módulo la lee: solo la
recorría public.f_actualiza_padre(), un script manual que copiaba id_codificador
y padre_codificador a cpat.procedimiento_administrativo y que nada llama (ni
código, ni funciones, ni triggers). La migración c4e8a1b27f30 ya había decidido
no crear la tabla en bases nuevas por la misma razón.

Ambas se eliminan con IF EXISTS: en una base creada con alembic no existen. Sin
CASCADE: si algún objeto depende de la tabla, la migración falla en vez de
borrarlo. La función se elimina primero porque lee la tabla.

El downgrade recrea la tabla vacía (con su secuencia y su clave primaria) y la
función; no restaura las filas.

Revision ID: 8b6f20dab3de
Revises: 60aa2be28f7c
Create Date: 2026-11-19 23:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "8b6f20dab3de"
down_revision = "60aa2be28f7c"
branch_labels = None
depends_on = None

TABLA_CODIGOS = [
    """
    CREATE TABLE public.codigos (
        id bigint NOT NULL,
        id_codificador integer,
        codigo character varying,
        descripcion text,
        fecha_inicio timestamp without time zone,
        fecha_fin timestamp without time zone,
        id_codificacion integer,
        info_extra jsonb,
        padre integer,
        id_codigo_padre_jerarquico integer,
        secuencia integer,
        fecha_cambio timestamp without time zone,
        identificador character varying,
        vigente boolean DEFAULT false,
        full_count integer,
        CONSTRAINT codigos_pkey PRIMARY KEY (id)
    )
    """,
    "CREATE SEQUENCE public.codigos_id_seq START WITH 1 INCREMENT BY 1 NO MINVALUE NO MAXVALUE CACHE 1",
    "ALTER SEQUENCE public.codigos_id_seq OWNED BY public.codigos.id",
    "ALTER TABLE ONLY public.codigos ALTER COLUMN id SET DEFAULT nextval('public.codigos_id_seq'::regclass)",
]

FUNCION_ACTUALIZA_PADRE = r"""
CREATE OR REPLACE FUNCTION public.f_actualiza_padre()
 RETURNS integer
 LANGUAGE plpgsql
AS $function$
declare
    _procedimiento RECORD;
    _nomina jsonb;
	_marco_normativo jsonb;
	_pago jsonb;
	_interop jsonb;
    cursor1 refcursor;
	_MONTH int4; 
	_YEAR int4;
	_count int4;
	_count_nf int4;
    _insql varchar := '';
    _pasql varchar := '';

/* Ejemplo de como invocar la función */
-- select * from public.f_actualiza_padre();
begin
    SET datestyle='ISO, DMY';

    _insql = 'select * from public.codigos';

	_count_nf := 0;
    open cursor1 for execute _insql;
    fetch cursor1 into _procedimiento;
    while found loop

  		raise notice '_procedimiento %', _procedimiento.codigo;
		
		select count(1) from cpat.procedimiento_administrativo 
		where codigo_procedimiento=_procedimiento.codigo
		into _count;

		if(_count > 0) then
			
			UPDATE cpat.procedimiento_administrativo SET  
				estado_modificacion_registro=true, 
				id_codificador=_procedimiento.id_codificador, 
				padre_codificador=_procedimiento.padre
			WHERE 
				codigo_procedimiento=_procedimiento.codigo;
			
		else
			raise notice 'codigo no encontrado: %', _procedimiento.codigo;
			_count_nf = (_count_nf + 1);
		end if;
	
    fetch cursor1 into _procedimiento;
    end loop;
    close cursor1;
    
	raise notice 'No encontrados: %', _count_nf;

    return 200;
exception
    when others then
    _insql = 'Error grave f_actualiza_padre: ' || SQLERRM || ';';
    raise notice '%', _insql::text;
    return 500;
end;
$function$
"""


def upgrade():
    op.execute("DROP FUNCTION IF EXISTS public.f_actualiza_padre()")
    op.execute("DROP TABLE IF EXISTS public.codigos")


def downgrade():
    # Solo la estructura: las filas de la carga original no se restauran
    for sentencia in TABLA_CODIGOS:
        op.execute(sentencia)
    op.execute(FUNCION_ACTUALIZA_PADRE)
