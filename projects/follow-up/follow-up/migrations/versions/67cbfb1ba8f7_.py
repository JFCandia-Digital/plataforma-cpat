"""empty message

Revision ID: 67cbfb1ba8f7
Revises: 1cb468de5fda
Create Date: 2025-09-25 13:53:36.475945

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '67cbfb1ba8f7'
down_revision = '1cb468de5fda'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    CREATE OR REPLACE FUNCTION public.f_get_form_for_oae(_form_id character varying, _oae_id character varying)
    RETURNS json
    LANGUAGE plpgsql
    AS $function$
    DECLARE
        _result json;
        _inssql varchar := '';
    BEGIN
        SELECT row_to_json(tb1) INTO _result FROM (
            SELECT ff.*,
            (
                SELECT row_to_json(tb2) FROM (
                    SELECT fow.* 
                    FROM form_oae_weighing fow
                    WHERE fow.form_id = _form_id::uuid
                    AND fow.oae_id = _oae_id::uuid
                    AND fow.deleted_at IS NULL
                ) tb2
            ) AS form_oae_weighing,
            (
                SELECT json_agg(tb3) FROM (
                    SELECT ss.*,
                    (
                        SELECT json_agg(tb4) FROM (
                            SELECT qq.*,
                            (
                                SELECT json_agg(tb5) FROM (
                                    SELECT i.* 
                                    FROM items_questions iq
                                    JOIN item i ON iq.item_id = i.id
                                    WHERE iq.question_id = qq.id 
                                    AND i.deleted_at IS NULL 
                                    AND iq.deleted_at IS NULL
                                    ORDER BY i.sequence ASC
                                ) tb5
                            ) AS item,
                            (
                                SELECT json_agg(tb6) FROM (
                                    SELECT 
                                        rr.id, rr.question_id, rr.oae_id, rr.item_id, 
                                        rr.metadata AS meta_data, rr.index_question, rr.weighing, 
                                        rr.active, rr.created_at, rr.update_at, rr.deleted_at 
                                    FROM responses rr
                                    WHERE rr.question_id = qq.id
                                    AND rr.oae_id = _oae_id::uuid
                                    AND rr.deleted_at IS NULL
                                ) tb6
                            ) AS responses
                            FROM question qq
                            WHERE qq.section_id = ss.id
                            AND qq.deleted_at IS NULL
                            ORDER BY qq.sequence ASC
                        ) tb4
                    ) AS question
                    FROM section ss
                    WHERE ss.form_id = ff.id
                    AND ss.deleted_at IS NULL
                    ORDER BY ss.sequence ASC
                ) tb3
            ) AS section,
            (
            SELECT row_to_json(o) 
            FROM public.oae o
            WHERE o.id = oae_id
            ) AS oae
            FROM form ff
            JOIN form_subgroup fs ON fs.form_id = ff.id
            JOIN oae_subgroup os ON os.subgroup_id = fs.subgroup_id
            WHERE ff.deleted_at IS NULL
            AND ff.id = _form_id::uuid
            AND os.oae_id = _oae_id::uuid
        ) tb1;
        RETURN _result;
    EXCEPTION
        WHEN OTHERS THEN
            _inssql := 'Error grave public.f_get_form_for_oae: ' || SQLERRM || ';';
            RAISE NOTICE '%', _inssql::text;
            RETURN '{"code": 500, "error": "Internal Server Error" }'::json;
    END;
    $function$;
    """)


def downgrade():
    op.execute(""" DROP FUNCTION IF EXISTS public.f_get_form_for_oae(character varying, character varying);""")
