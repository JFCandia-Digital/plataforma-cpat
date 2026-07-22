"""empty message

Revision ID: b51d8bee9f05
Revises: efc1d0c5debc
Create Date: 2025-08-06 11:56:38.598164

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = 'b51d8bee9f05'
down_revision = 'efc1d0c5debc'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    DROP FUNCTION IF EXISTS plan.f_score_subdimensions(character varying);

    CREATE OR REPLACE FUNCTION plan.f_score_subdimensions(_oae_id character varying)
    RETURNS json
    LANGUAGE plpgsql
    AS $function$
        DECLARE
            _inssql varchar := '';
            _score JSON;
            _instruments RECORD;

            -- ejemplo para invocar funcion
            --select * from plan.f_score_subdimensions('bb00b538-7a1d-4d73-958b-593526852cba');
        BEGIN
            SET datestyle='ISO, DMY';

            SELECT json_agg(tbd) data FROM ( 
                SELECT d.id dimension_id, d.name as dimension_name, d.label as dimension_label,
                    (
                        SELECT json_agg(tb1) FROM (
                            SELECT i.id as instrument_id, i.name as instrument_name, i.label as instrument_label,
                            (SELECT statistic FROM plan.instruments_oaes_statistics WHERE instrument_id = i.id AND oae_id = _oae_id::uuid LIMIT 1) AS oaes_statistics,
                            (
                                SELECT json_agg(tb2) FROM (
                                    SELECT s.id as subdimension_id, s.name as subdimension_name, s.threshold_1, s.threshold_2, s.threshold_3, s.threshold_4,
                                        (
                                            SELECT json_agg(tb3) FROM (
                                                SELECT c.id as criteria_id, c.name as criteria_name, c.label as criteria_label,
                                                    (
                                                        SELECT json_agg(tb4) FROM (
                                                            SELECT cso.id, cso.criteria_id, cso.oae_id, cso.score_max, cso.score_oae, cso.score_weighing, cso.score_level, cso.score_percentage
                                                            FROM plan.criteria_scores_oaes cso
                                                            WHERE cso.deleted_at IS NULL 
                                                            AND cso.oae_id = _oae_id::uuid
                                                            AND cso.criteria_id = c.id
                                                        ) tb4 
                                                    ) AS score_oae      
                                            FROM plan.criteria c 
                                            WHERE s.id = c.subdimension_id 
                                            AND c.deleted_at IS NULL
                                            ) tb3 
                                        ) AS criteria                
                                    FROM plan.subdimensions s 
                                    WHERE i.id = s.instrument_id AND s.deleted_at IS NULL
                                ) tb2
                            ) AS subdimension
                            FROM plan.instruments i 
                            WHERE i.id IN (
                                SELECT s.instrument_id FROM plan.subdimensions s WHERE id IN (
                                    SELECT subdimension_id FROM plan.criteria WHERE id IN (
                                        SELECT criteria_id FROM plan.criteria_scores_oaes WHERE oae_id = _oae_id::uuid
                                    )
                                ) GROUP BY s.instrument_id
                            )
                            AND d.id = i.dimension_id AND i.deleted_at IS NULL
                        ) tb1
                    ) AS instrument
                FROM plan.dimensions d 
                WHERE d.deleted_at IS NULL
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
    op.execute("""
        DROP FUNCTION IF EXISTS plan.f_score_subdimensions(character varying);
    """)