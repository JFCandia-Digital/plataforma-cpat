"""empty message

Revision ID: 17971835688f
Revises: 1bf74dd2198d
Create Date: 2025-04-23 09:35:05.520162

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '17971835688f'
down_revision = '1bf74dd2198d'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    CREATE OR REPLACE FUNCTION public.f_registry_percentage(
        _form_id character varying,
        _oae_id character varying,
        _user_id character varying,
        _user_name character varying,
        _now character varying
    )
     RETURNS integer
     LANGUAGE plpgsql
    AS $function$
    declare
        _questions RECORD;
        _responses RECORD;
        _responses_test RECORD;
        _inssql varchar := '';
        _ressql varchar := '';
        _json varchar := '';
        _uuid varchar := '';
        _weighing_form integer := 0;
        _weighing_question integer := 0;
        _count_q integer := 0;
        _count_r integer := 0;
        _count_alt integer := 0;
        cursor1 refcursor;
        cursor2 refcursor;

    --select * from oae where descripcion ilike '%hacienda%'
    --select * from user
    /*
    select * from public.f_registry_percentage(
        'ababd678-7c74-4d59-af40-da536c5258a7',
        '78df4e68-8d78-4608-8183-a9a7c58eefd8',
        'fdd60a24-a80c-405f-b5ba-ff3450810b9c',
        'Usuario Nuevo',
        '2025-04-09 12:52:32'
    )
    */
    begin
        SET datestyle='ISO, DMY';

        _json := '{"user_id": "'|| _user_id || '", "user_name": "'|| _user_name || '"}';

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
            _count_q := (_count_q + 1);

            if _questions."type" = 'Numeric' then
                select count(1) from public.responses r 
                where r.question_id = _questions.id
                and r.oae_id::text = _oae_id
                and r.metadata->>'denominator_response' is not null
                and r.metadata->>'numerator_response' is not null
                and r.deleted_at is null
                into _count_alt;
            else
                select count(1) from public.responses r 
                where r.question_id = _questions.id
                and r.oae_id::text = _oae_id
                and r.metadata->>'text_response' is not null
                and r.deleted_at is null
                into _count_alt;
            end if;

            if _count_alt > 0 THEN
                _count_r = (_count_r + 1); 
            end if;

            fetch cursor1 into _questions;
        end loop;
        close cursor1;

        _weighing_form := ROUND((_count_r * 100) / _count_q);
        if _weighing_form > 100 THEN
            _weighing_form := 100;
        end if;

        -- Insertar o actualizar el peso en form_oae_weighing
        if((select count(1) from public.form_oae_weighing fo where fo.form_id::text = _form_id and fo.oae_id::text = _oae_id and fo.deleted_at is null) = 0) then
            INSERT INTO public.form_oae_weighing (form_id, oae_id, weighing, created_at, update_at,updated_by) VALUES (_form_id::uuid, _oae_id::uuid, _weighing_form, _now::timestamp, _now::timestamp,_json::json);
        else
            UPDATE public.form_oae_weighing SET updated_by=_json::json, weighing=_weighing_form, update_at=_now::timestamp WHERE form_id=_form_id::uuid and oae_id=_oae_id::uuid;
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
    op.execute("""
    DROP FUNCTION IF EXISTS public.f_registry_percentage(character varying, character varying, character varying, character varying, character varying);
    """)


    

