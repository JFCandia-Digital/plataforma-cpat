"""empty message

Revision ID: 9b948fa1b5ba
Revises: f97f1be8b9ba
Create Date: 2026-07-10 13:00:26.714833

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '9b948fa1b5ba'
down_revision = 'f97f1be8b9ba'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE OR REPLACE FUNCTION public.f_registry_percentage(_form_id character varying, _oae_id character varying, _user_id character varying, _user_name character varying, _now character varying, _rol_name character varying)
         RETURNS integer
         LANGUAGE plpgsql
        AS $function$
        DECLARE
            _json jsonb := NULL;
            _weighing_form integer := 0;
            _count_q integer := 0;
            _count_r integer := 0;
            _excluded_roles TEXT[] := ARRAY['super_admin', 'admin_agenda'];
            _date_now TIMESTAMP;
            _now_ts TIMESTAMP;
            _is_excluded BOOLEAN;
        BEGIN
            _now_ts := _now::timestamp;
            _is_excluded := _rol_name = ANY(_excluded_roles);

            IF NOT _is_excluded THEN
                _json := jsonb_build_object('user_id', _user_id, 'user_name', _user_name);
                _date_now := _now_ts;
            END IF;

            IF NOT EXISTS (SELECT 1 FROM public.form ff WHERE ff.id::text = _form_id AND ff.deleted_at IS NULL) THEN
                RETURN 404;
            END IF;

            SELECT 
                COUNT(q.id),
                COUNT(CASE 
                    WHEN q.type = 'Numeric' AND (r.metadata->>'denominator_response' IS NOT NULL AND r.metadata->>'numerator_response' IS NOT NULL) THEN 1
                    WHEN q.type <> 'Numeric' AND r.metadata->>'text_response' IS NOT NULL THEN 1
                    ELSE NULL
                END)
            INTO _count_q, _count_r
            FROM public."section" s 
            JOIN public.question q ON q.section_id = s.id 
            LEFT JOIN public.responses r ON r.question_id = q.id AND r.oae_id::text = _oae_id  AND r.deleted_at IS NULL
            WHERE s.form_id::text = _form_id 
              AND q.optional IS NOT TRUE 
              AND s.deleted_at IS NULL 
              AND q.deleted_at IS NULL;


            IF _count_q = 0 THEN
                _weighing_form := 0;
            ELSE
                _weighing_form := ROUND((_count_r * 100) / _count_q);
            END IF;

            IF _weighing_form > 100 THEN
                _weighing_form := 100;
            END IF;


            INSERT INTO public.form_oae_weighing 
                (form_id, oae_id, weighing, created_at, update_at, updated_by, last_updated) 
            VALUES 
                (_form_id::uuid, _oae_id::uuid, _weighing_form, _now_ts, _now_ts, _json, _date_now)
            ON CONFLICT (form_id, oae_id) 
            DO UPDATE SET 
                weighing = EXCLUDED.weighing,  
                update_at = EXCLUDED.update_at,     
                last_updated = CASE WHEN _is_excluded THEN form_oae_weighing.last_updated ELSE EXCLUDED.last_updated END,
                updated_by = CASE WHEN _is_excluded THEN form_oae_weighing.updated_by ELSE EXCLUDED.updated_by END;

            RETURN _weighing_form;

        EXCEPTION
            WHEN OTHERS THEN
                RAISE NOTICE 'Error grave f_registry_percentage: %;', SQLERRM;
                RETURN 500;
        END;
        $function$;
     """)


def downgrade():
    pass
