"""empty message

Revision ID: 2f6e98fc7f45
Revises: feac947eeb26
Create Date: 2025-07-02 11:31:13.285540

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '2f6e98fc7f45'
down_revision = 'feac947eeb26'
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
    DECLARE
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
    BEGIN
        SET datestyle='ISO, DMY';

        _json := '{"user_id": "'|| _user_id || '", "user_name": "'|| _user_name || '"}';

        IF ((SELECT COUNT(1) FROM public.form ff WHERE ff.id::text = _form_id AND ff.deleted_at IS NULL) = 0) THEN
            RETURN 404;
        END IF;

        _inssql = 'SELECT q.* FROM public."section" s 
                   JOIN public.question q ON q.section_id = s.id 
                   WHERE s.form_id = ''' || _form_id || ''' 
                   AND q.optional IS NOT TRUE 
                   AND s.deleted_at IS NULL 
                   AND q.deleted_at IS NULL 
                   ORDER BY s."sequence" ASC, q."sequence" ASC';

        OPEN cursor1 FOR EXECUTE _inssql;
        FETCH cursor1 INTO _questions;
        WHILE FOUND LOOP
            _weighing_question := 0;
            _count_q := (_count_q + 1);

            IF _questions."type" = 'Numeric' THEN
                SELECT COUNT(1) INTO _count_alt
                FROM public.responses r 
                WHERE r.question_id = _questions.id
                  AND r.oae_id::text = _oae_id
                  AND r.metadata->>'denominator_response' IS NOT NULL
                  AND r.metadata->>'numerator_response' IS NOT NULL
                  AND r.deleted_at IS NULL;
            ELSE
                SELECT COUNT(1) INTO _count_alt
                FROM public.responses r 
                WHERE r.question_id = _questions.id
                  AND r.oae_id::text = _oae_id
                  AND r.metadata->>'text_response' IS NOT NULL
                  AND r.deleted_at IS NULL;
            END IF;

            IF _count_alt > 0 THEN
                _count_r := (_count_r + 1); 
            END IF;

            FETCH cursor1 INTO _questions;
        END LOOP;
        CLOSE cursor1;

        _weighing_form := ROUND((_count_r * 100) / _count_q);
        IF _weighing_form > 100 THEN
            _weighing_form := 100;
        END IF;

        IF ((SELECT COUNT(1) FROM public.form_oae_weighing fo 
             WHERE fo.form_id::text = _form_id 
               AND fo.oae_id::text = _oae_id 
               AND fo.deleted_at IS NULL) = 0) THEN
            INSERT INTO public.form_oae_weighing 
                (form_id, oae_id, weighing, created_at, update_at, updated_by) 
            VALUES 
                (_form_id::uuid, _oae_id::uuid, _weighing_form, _now::timestamp, _now::timestamp, _json::json);
        ELSE
            UPDATE public.form_oae_weighing 
            SET updated_by = _json::json, 
                weighing = _weighing_form, 
                update_at = _now::timestamp 
            WHERE form_id = _form_id::uuid 
              AND oae_id = _oae_id::uuid;
        END IF;

        RETURN _weighing_form;
    EXCEPTION
        WHEN OTHERS THEN
            _inssql := 'Error grave f_registry_percentage: ' || SQLERRM || ';';
            RAISE NOTICE '%', _inssql::text;
            RETURN 500;
    END;
    $function$;
    """)

def downgrade():
    op.execute("DROP FUNCTION IF EXISTS public.f_registry_percentage(varchar, varchar, varchar, varchar, varchar);")