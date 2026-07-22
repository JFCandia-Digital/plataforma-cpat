"""empty message

Revision ID: 0d5e1bac9c25
Revises: 2b3b2f369d91
Create Date: 2025-08-27 15:02:45.683811

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0d5e1bac9c25'
down_revision = '2b3b2f369d91'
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
            --select * from plan.f_prioritized_subdimensions('67726f10-8ed0-4fd5-8a6c-4b8848efa1ab');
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
                                            (
                                                SELECT json_agg(tb3) FROM (
                                                    SELECT 
                                                        am.id activity_id,
                                                        am.initiative_oae_id,
                                                        am.label as activity_code,
                                                        am.name as activity,
                                                        am.description,
                                                        am.start_date,
                                                        am.end_date,
                                                        am.observation,
                                                        am.sequence,
                                                        am.type_id,
                                                        case 
                                                            when am.type_id = 1 then 'Actividad'
                                                            when am.type_id = 2 then 'Hito'
                                                            else null
                                                        end as type_activity,
                                                        am.predefined
                                                    FROM plan.activities_milestones am
                                                    WHERE am.deleted_at IS NULL 
                                                    AND am.initiative_oae_id = io.id
                                                    order by am."sequence"
                                                ) tb3 
                                            ) AS activities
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
    op.execute(
        """
        DROP FUNCTION IF EXISTS plan.f_prioritized_subdimensions(character varying);
        """
    )