"""empty message

Revision ID: f80b5943da5b
Revises: ea2b652518fb
Create Date: 2025-08-29 15:48:42.927117

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = 'f80b5943da5b'
down_revision = 'ea2b652518fb'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        """
        CREATE OR REPLACE FUNCTION plan.f_prioritized_subdimensions(_oae_id character varying)
         RETURNS json
         LANGUAGE plpgsql
        AS $function$
        DECLARE
            _inssql varchar := '';
            _prioritized JSON;
            _instruments RECORD;

            -- ejemplo para invocar funcion
            -- select * from plan.f_prioritized_subdimensions('67726f10-8ed0-4fd5-8a6c-4b8848efa1ab');
        BEGIN
            SET datestyle='ISO, DMY';

            SELECT json_agg(tbd) data FROM (
                select 
                    d.id as dimension_id, d.name as dimension, i.id as instrument_id, i."name" as instrument,
                    (
                        SELECT json_agg(tb2) FROM (
                            SELECT 
                                s.id as subdimension_id, s.name as subdimension_name, s.threshold_1, s.threshold_2, s.threshold_3, s.threshold_4,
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
                                                        'Hito' as type_milestone,
                                                        am.predefined,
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
                                                                AND amm.initiative_oae_id = io.id
                                                                order by amm."sequence"
                                                            ) tb4 
                                                        ) AS activities
                                                    FROM plan.activities_milestones am
                                                    WHERE am.deleted_at IS NULL
                                                    AND am.type_id = 2
                                                    AND am.initiative_oae_id = io.id
                                                    order by am."sequence"
                                                ) tb3 
                                            ) AS milestones
                                        FROM plan.initiatives_oaes io
                                        WHERE io.deleted_at IS NULL 
                                        AND io.oae_id = _oae_id::uuid
                                        AND io.subdimension_id = s.id
                                        order by io.name
                                    ) tb2 
                                ) AS initiatives
                            FROM plan.subdimensions s
                            join plan.subdimensions_scores_oaes sso on s.id = sso.subdimension_id
                            where s.deleted_at is null and sso.deleted_at is null
                            and s.instrument_id = i.id
                            and sso.oae_id = _oae_id::uuid
                            and sso.prioritized is true
                            order by s."sequence"
                        ) tb2 
                    ) AS subdimensions
                from plan.dimensions d 
                join plan.instruments i on d.id = i.dimension_id
                where i.id in (
                    select ios.instrument_id from plan.instruments_oaes_statistics ios where ios.oae_id = _oae_id::uuid
                )
                order by d."sequence"
            ) tbd INTO _prioritized;

            RETURN _prioritized;

        EXCEPTION
            WHEN OTHERS THEN
                _inssql := 'Error grave f_prioritized_subdimensions: ' || SQLERRM || ';';
                RAISE NOTICE '%', _inssql::text;
                RETURN '{"code": 500, "error": "Internal Server Error" }'::json;
        END;
        $function$;
        """
    )

def downgrade():
    op.execute("DROP FUNCTION IF EXISTS plan.f_prioritized_subdimensions(character varying);")