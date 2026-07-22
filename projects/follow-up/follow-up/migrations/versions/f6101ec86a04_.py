"""empty message

Revision ID: f6101ec86a04
Revises: 465dd805ed7c
Create Date: 2026-03-11 17:32:07.126037

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f6101ec86a04'
down_revision = '465dd805ed7c'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE OR REPLACE FUNCTION plan.f_prioritized_subdimensions(_oae_id character varying)
         RETURNS json
         LANGUAGE plpgsql
        AS $function$
                        DECLARE
                            _inssql varchar := '';
                            _prioritized JSON;
                            _instruments RECORD;
                        BEGIN
                            SET datestyle='ISO, DMY';
                        
                            SELECT json_agg(tbd) data FROM (
                                select 
                                    d.id as dimension_id, d.name as dimension, i.id as instrument_id, i."name" as instrument, i.label as instrument_label,
                                    (
                                        SELECT json_agg(tb2) FROM (
                                            SELECT 
                                                s.id as subdimension_id, s.name as subdimension_name, 
                                                s.threshold_1, s.threshold_2, s.threshold_3, s.threshold_4,
                                                s."sequence", 0 as count_completed,
                                                (
                                                    SELECT json_agg(tb2) FROM (
                                                        select 
                                                            io.id as initiative_oae_id,
                                                            io.subdimension_id,
                                                            io.oae_id,
                                                            io.label as initiative_code,
                                                            io.name initiative,
                                                            io.description,
                                                            io.gap,
                                                            io.objetive,
                                                            io.responsible_area_id,
                                                            io.cost_id,
                                                            io.process_indicator,
                                                            io.impact_indicator,
                                                            io.evaltic_code,
                                                            io.observation,
                                                            io.completed,
                                                            va."text" as responsible_area,
                                                            ec."text" as "cost",
                                                            (
                                                                SELECT json_agg(tb3) FROM (
                                                                    SELECT 
                                                                        am.id milestone_id,
                                                                        am.initiative_oae_id,
                                                                        am.label as milestone_code,
                                                                        am.name as milestone,
                                                                        am.description,
                                                                        am.start_date,
                                                                        am.end_date,
                                                                        am.observation,
                                                                        am.sequence,
                                                                        am.type_id,
                                                                        am.type_milestone as type_milestone,
                                                                        am.predefined,
                                                                        am.updated_by,
                                                                        am.status,
                                                                        am.not_applicable,
                                                                        am.response,
                                                                        am.postponed,
                                                                        am.prev_mil_date,
                                                                        (
                                                                            SELECT json_agg(tb4) FROM (
                                                                                SELECT 
                                                                                    amm.id activity_id,
                                                                                    amm.initiative_oae_id,
                                                                                    amm.label as activity_code,
                                                                                    amm.name as activity,
                                                                                    amm.description,
                                                                                    amm.start_date,
                                                                                    amm.end_date,
                                                                                    amm.observation,
                                                                                    amm.sequence,
                                                                                    amm.type_id,
                                                                                    'Actividad' as type_activity,
                                                                                    amm.predefined
                                                                                FROM plan.activities_milestones amm
                                                                                WHERE amm.deleted_at IS NULL
                                                                                AND amm.type_id = 1
                                                                                AND am."label" = amm.parent_id
                                                                                AND amm.initiative_oae_id = io.id
                                                                                ORDER BY amm."sequence"
                                                                            ) tb4 
                                                                        ) AS activities
                                                                    FROM plan.activities_milestones am
                                                                    WHERE am.deleted_at IS NULL
                                                                    AND am.type_id = 2
                                                                    AND am.initiative_oae_id = io.id
                                                                    ORDER BY am."sequence"
                                                                ) tb3 
                                                            ) AS milestones
                                                        FROM plan.initiatives_oaes io
                                                        left join plan.v_responsible_area va on io.responsible_area_id = va.id::text  
                                                        left join plan.v_estimated_costs ec on io.cost_id = ec.id::text 
                                                        WHERE io.deleted_at IS NULL 
                                                        AND io.oae_id = _oae_id::uuid
                                                        AND io.subdimension_id = s.id
                                                        ORDER BY io.name
                                                    ) tb2 
                                                ) AS initiatives
                                            FROM plan.subdimensions s
                                            JOIN plan.subdimensions_scores_oaes sso ON s.id = sso.subdimension_id
                                            WHERE s.deleted_at IS NULL AND sso.deleted_at IS NULL
                                            AND s.instrument_id = i.id
                                            AND sso.oae_id = _oae_id::uuid
                                            AND sso.prioritized IS TRUE
                                            ORDER BY s."sequence"
                                        ) tb2 
                                    ) AS subdimensions
                                FROM plan.dimensions d 
                                JOIN plan.instruments i ON d.id = i.dimension_id
                                WHERE i.id IN (
                                    SELECT ios.instrument_id FROM plan.instruments_oaes_statistics ios WHERE ios.oae_id = _oae_id::uuid
                                )
                                ORDER BY d."sequence"
                            ) tbd INTO _prioritized;
                        
                            RETURN _prioritized;
                        
                        EXCEPTION
                            WHEN OTHERS THEN
                                _inssql := 'Error grave f_prioritized_subdimensions: ' || SQLERRM || ';';
                                RAISE NOTICE '%', _inssql::text;
                                RETURN '{"code": 500, "error": "Internal Server Error" }'::json;
                        END;
                        $function$;
        """)


def downgrade():
    op.execute(""" DROP FUNCTION plan.f_prioritized_subdimensions(varchar); """)
