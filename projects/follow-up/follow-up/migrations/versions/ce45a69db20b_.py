"""empty message

Revision ID: ce45a69db20b
Revises: 37bfe8e10795
Create Date: 2025-04-02 16:36:48.479714

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'ce45a69db20b'
down_revision = '37bfe8e10795'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    -- Crear o reemplazar la función f_registry_percentage
    CREATE OR REPLACE FUNCTION public.f_registry_percentage(_form_id character varying, _oae_id character varying)
     RETURNS integer
     LANGUAGE plpgsql
    AS $function$
    declare
    	_questions RECORD;
    	_responses RECORD;
        _inssql varchar := '';
        _ressql varchar := '';
    	_uuid varchar := '';
        _weighing_form integer := 0;
    	_weighing_question integer := 0;
        cursor1 refcursor;
        cursor2 refcursor;

    -- select * from public.f_registry_percentage('11b96997-5af4-42e5-9c9a-0c3476032904','390c9360-3ab4-4f5e-ae54-3cafe22f1a6e')
    begin
        SET datestyle='ISO, DMY';

        -- Verificar si el formulario
        if((select count(1) from public.form ff where ff.id::text = _form_id and ff.deleted_at is null) = 0) then
            return 404;
        end if;

        -- Buscar todas las preguntas del formulario
        _inssql = 'select q.* from public."section" s join public.question q on q.section_id = s.id where s.form_id = ''' || _form_id || ''' and s.deleted_at is null and q.deleted_at is null order by s."sequence" asc, q."sequence" asc';

        open cursor1 for execute _inssql;
        fetch cursor1 into _questions;
        while found loop
            _weighing_question := 0;

            -- Buscar todas las respuestas del formulario
            _ressql = 'select * from public.responses r where r.question_id = ''' || _questions.id || ''' and r.oae_id::text = ''' || _oae_id || ''' and r.deleted_at is null';
            open cursor2 for execute _ressql;
            fetch cursor2 into _responses;
            while found loop
                if _responses.weighing > _weighing_question then
                    _weighing_question := _responses.weighing;
                end if;
                fetch cursor2 into _responses;
            end loop;
            close cursor2;

            _weighing_form = (_weighing_form + _weighing_question);

            fetch cursor1 into _questions;
        end loop;
        close cursor1;

        _weighing_form = (_weighing_form / 100);

        -- Insertar o actualizar el peso en form_oae_weighing
        if((select count(1) from public.form_oae_weighing fo where fo.form_id::text = _form_id and fo.oae_id::text = _oae_id and fo.deleted_at is null) = 0) then
            INSERT INTO public.form_oae_weighing (form_id, oae_id, weighing, created_at, update_at) VALUES (_form_id::uuid, _oae_id::uuid, _weighing_form, now(), now());
        else
            UPDATE public.form_oae_weighing SET weighing=_weighing_form, update_at=now() WHERE form_id=_form_id::uuid and oae_id=_oae_id::uuid;
        end if;

        return _weighing_form;
    exception
        when others then
            _inssql = 'Error grave f_registry_percentage: ' || SQLERRM || ';';
            raise notice '%', _inssql::text;
            return 500;
    end;
    $function$;
    """)


def downgrade():
    op.execute("DROP FUNCTION IF EXISTS public.f_registry_percentage(character varying, character varying)")

