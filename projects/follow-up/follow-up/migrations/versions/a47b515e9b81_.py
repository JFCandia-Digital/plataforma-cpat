"""empty message

Revision ID: a47b515e9b81
Revises: c76c060044a1
Create Date: 2025-10-13 10:53:19.050240

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = 'a47b515e9b81'
down_revision = 'c76c060044a1'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" DROP FUNCTION IF EXISTS plan.f_score_subdimensions(character varying)""")
    op.execute("""
        CREATE OR REPLACE FUNCTION plan.f_score_subdimensions(_oae_id character varying)
         RETURNS json
         LANGUAGE plpgsql
        AS $function$
        DECLARE
            _inssql varchar := '';
            _score JSON;
            _instruments RECORD;
            -- ejemplo para invocar funcion
            --select * from plan.f_score_subdimensions('10e99fd0-fcc6-4d0f-8bd8-608bffdb0423');
        BEGIN
            SET datestyle='ISO, DMY';
        
            SELECT json_agg(tbd) data FROM (
                SELECT 
                    d.id dimension_id, d.name as dimension_name, d.label as dimension_label, 
                    ii.id as instrument_id, ii."name" as instrument,
                    (
                        SELECT json_agg(tb1) FROM (
                            SELECT i.id as instrument_id, i.name as instrument_name, i.label as instrument_label,
                            (SELECT statistic FROM plan.instruments_oaes_statistics WHERE instrument_id = i.id AND oae_id = _oae_id::uuid LIMIT 1) AS oaes_statistics,
                            (
                                SELECT json_agg(tb2) FROM (
                                    SELECT s.id as subdimension_id, s.name as subdimension_name, s.threshold_1, s.threshold_2, s.threshold_3, s.threshold_4,
                                        (
                                            SELECT json_agg(tb4) FROM (
                                                SELECT 
                                                    sso.id, sso.subdimension_id, sso.oae_id, 
                                                    sso.prioritized, sso.score_max, sso.score_oae, 
                                                    sso.score_weighing, sso.score_level, sso.score_percentage
                                                FROM plan.subdimensions_scores_oaes sso
                                                WHERE sso.deleted_at IS NULL 
                                                AND sso.oae_id = _oae_id::uuid
                                                AND sso.subdimension_id = s.id
                                                AND sso.not_applicable is false
                                                AND sso.deleted_at IS NULL
                                            ) tb4 
                                        ) AS score_oae 
                                    FROM plan.subdimensions s 
                                    JOIN plan.subdimensions_scores_oaes score on s.id = score.subdimension_id and score.oae_id = _oae_id::uuid
                                    WHERE i.id = s.instrument_id AND s.deleted_at IS NULL
                                    AND (
                                        (s.instrument_id in ('eb9e6713-5dff-440a-873a-a0530cdca1f4') and score.score_max > 0)
                                        or
                                        (s.instrument_id not in ('eb9e6713-5dff-440a-873a-a0530cdca1f4'))
                                    )
                                    AND s.deleted_at IS NULL
                                    order by s."sequence"
                                ) tb2
                            ) AS subdimension
                            FROM plan.instruments i 
                            WHERE i.id IN (
                                SELECT s.instrument_id FROM plan.subdimensions s WHERE id IN (
                                    SELECT subdimension_id FROM plan.subdimensions_scores_oaes WHERE oae_id = _oae_id::uuid
                                ) GROUP BY s.instrument_id
                            )
                            AND d.id = i.dimension_id AND i.id = ii.id AND i.deleted_at IS NULL
                        ) tb1
                    ) AS instrument
                FROM plan.dimensions d 
                JOIN plan.instruments ii ON d.id = ii.dimension_id
                WHERE d.deleted_at IS null and
                ii.id IN (
                    SELECT ios.instrument_id FROM plan.instruments_oaes_statistics ios WHERE ios.oae_id = _oae_id::uuid
                ) order by d."sequence", ii."sequence"
            ) tbd INTO _score;
        
            RETURN _score;
        
        EXCEPTION
            WHEN OTHERS THEN
                _inssql := 'Error grave f_score_subdimensions: ' || SQLERRM || ';';
                RAISE NOTICE '%', _inssql::text;
                RETURN '{"code": 500, "error": "Internal Server Error" }'::json;
        END;
        $function$;
    """)


def downgrade():
    op.execute(""" DROP FUNCTION IF EXISTS plan.f_score_subdimensions(character varying)""")
