"""empty message

Revision ID: 637cb5239c4f
Revises: f2f51530fab7
Create Date: 2025-12-01 16:25:57.101577

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '637cb5239c4f'
down_revision = 'f2f51530fab7'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE OR REPLACE FUNCTION history.f_registry_plans_history(_law_id character varying, _period_id character varying)
         RETURNS integer
         LANGUAGE plpgsql
        AS $function$
                declare
                    _law RECORD;    
                    _period RECORD;
                    _period_plan RECORD;
                    _oae RECORD;
                    _plan_metadata json;
                    _inssql varchar := '';
                    _grosql varchar := '';
                    _count integer := 0;
                    _count_period integer := 0;
                    cursor1 refcursor;
                
                begin
                    SET datestyle='ISO, DMY';
                
                    -- Verificar si el periodo pertenece a la agenda
                    if((select count(1) from public."period" p where p.deleted_at is null and p.law_id::text = _law_id and p.id::text = _period_id) = 0) then
                        return 404;
                    end if;
                
                    -- Buscar la información del periodo y agenda
                    select p.law_id, l.name as law_name, p.id as period_id, p.name as period_name, p.start as period_start
                    from public."period" p  
                    join public."law" l on l.id = p.law_id
                    where 
                        l.deleted_at is null 
                        and p.deleted_at is null
                        and p.law_id::text = _law_id
                        and p.id::text = _period_id
                    into _period;
                
                    -- Buscar los subgrupos de oae
                    _inssql = '
                        select 
                            os.oae_id, os.subgroup_id, o.codigo, o.codigo_dipres, o.descripcion 
                        from subgroup s 
                        join oae_subgroup os on s.id = os.subgroup_id
                        join public.oae o on os.oae_id = o.id
                        where s.law_id = ''' || _period.law_id ||'''
                            and o.deleted_at is null
                            and s.deleted_at is null 
                            and os.deleted_at is null
                        group by 
                            os.oae_id, os.subgroup_id, o.codigo, o.codigo_dipres, o.descripcion';
                
                    open cursor1 for execute _inssql;
                    fetch cursor1 into _oae;
                    while found loop
                
                        -- Verificar si ya existe información en la tabla de respuestas previas
                        select count(1) from history.plans_history
                        where deleted_at is null 
                        and law_id = _period.law_id 
                        and period_id = _period.period_id 
                        and oae_id = _oae.oae_id
                        into _count;
                
                        -- Registrar si tiene respuesta y no tiene respuestas anteriores
                        if _count = 0 then
                            select * from public.period_plan where oae_id = _oae.oae_id and period_id = _period.period_id into _period_plan;
                
                            -- Armar el objeto del campo metadata
                            SELECT json_agg(tbd) data FROM (
                                select 
                                    d.id as dimension_id, d.name as dimension, i.id as instrument_id, i."name" as instrument,
                                    (
                                        SELECT json_agg(tb2) FROM (
                                            SELECT 
                                                s.id as subdimension_id, s.name as subdimension_name, 
                                                s.threshold_1, s.threshold_2, s.threshold_3, s.threshold_4,
                                                s."sequence", 0 as count_completed,
                                                sso.prioritized, sso.not_applicable, sso.score_max, sso.score_oae, 
                                                sso.score_weighing,sso.score_level, sso.score_percentage, sso.score_detail,  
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
                                                        AND io.oae_id = 'e39e0727-cb33-44cd-8855-8fb511980a76'::uuid
                                                        AND io.subdimension_id = s.id
                                                        ORDER BY io.name
                                                    ) tb2 
                                                ) AS initiatives
                                            FROM plan.subdimensions s
                                            JOIN plan.subdimensions_scores_oaes sso ON s.id = sso.subdimension_id
                                            WHERE s.deleted_at IS NULL AND sso.deleted_at IS NULL
                                            AND s.instrument_id = i.id
                                            AND sso.oae_id = 'e39e0727-cb33-44cd-8855-8fb511980a76'::uuid
                                            AND sso.prioritized IS TRUE
                                            ORDER BY s."sequence"
                                        ) tb2 
                                    ) AS subdimensions
                                FROM plan.dimensions d 
                                JOIN plan.instruments i ON d.id = i.dimension_id
                                WHERE i.id IN (
                                    SELECT ios.instrument_id FROM plan.instruments_oaes_statistics ios WHERE ios.oae_id = 'e39e0727-cb33-44cd-8855-8fb511980a76'::uuid
                                )
                                ORDER BY d."sequence"
                            ) tbd 
                            into _plan_metadata;
                        
                            -- Insertar el respaldo del periodo anterior
                            INSERT INTO history.plans_history(
                                id, law_id, law_name, 
                                period_id, period_name, period_sent_at,
                                oae_id, oae_code, oae_name, 
                                plan_metadata, anio,
                                active, created_at, update_at
                            )
                            VALUES(
                                gen_random_uuid(), _period.law_id, _period.law_name, 
                                _period.period_id, _period.period_name, _period_plan.sent_at,
                                _oae.oae_id, _oae.codigo, _oae.descripcion, 
                                _plan_metadata, EXTRACT(YEAR FROM _period.period_start),
                                true, now(), now()
                            );
                            
                        end if;
                    fetch cursor1 into _oae;
                    end loop;
                    close cursor1;
                
                    return 200;
                exception
                    when others then
                        _inssql = 'Error grave f_registry_plans_history: ' || SQLERRM || ';';
                        raise notice '%', _inssql::text;
                        return 500;
                end;
                $function$;   
    """)


def downgrade():
    op.execute(""" DROP FUNCTION IF EXISTS history.f_registry_plans_history(_law_id character varying, _period_id character varying) """)
