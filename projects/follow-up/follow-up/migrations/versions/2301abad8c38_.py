"""empty message

Revision ID: 2301abad8c38
Revises: dc134bf9c84b
Create Date: 2026-03-27 09:22:33.145285

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '2301abad8c38'
down_revision = 'dc134bf9c84b'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" 
        CREATE OR REPLACE FUNCTION public.f_period_state(_law_id character varying, _oae_id character varying, _rol_name character varying, _now character varying)
         RETURNS json
         LANGUAGE plpgsql
        AS $function$
            declare
                _period RECORD;
                _law RECORD;
                _oae RECORD;
                _period_form RECORD;
                _period_plan RECORD;
                _period_implement RECORD;
                _form_state RECORD;
                _plan_state RECORD;
                _implement_state RECORD;
                _updated_implement RECORD;
                _form_disabled boolean := true;
                _plan_disabled boolean := true;
                _implement_disabled boolean := true;
                _result JSON;
                _json_form JSON;
                _json_plan JSON;
                _json_implement JSON;
                _inssql varchar := '';
                _count integer := 0;
                _anio integer := 0;
                _total_milestones integer := 0;
                _finalized_milestones integer := 0;
                _first_form boolean := true;
                _first_plan boolean := true;
                _first_implement boolean := true;
                /*
                select * from public.f_period_state(
                    'dc5cd80e-5938-4f9c-9234-b6a41abe1cbd',
                    '78df4e68-8d78-4608-8183-a9a7c58eefd8',
                    'admin_institucional',
                    '2027-03-11 12:25:30'
                )
                */
            begin
                SET datestyle='ISO, DMY';

                if((select count(1) from public.oae o where o.id::text = _oae_id) < 1) then
                    return '{}'::json;

                else

                    select * from public.law where id::text = _law_id into _law;

                    select count(1) from public."period" p where p.start < _now::timestamp and p.end > _now::timestamp and deleted_at is null 
                    into _count;

                    if(_count > 0) then

                        select p.* from public."period" p 
                        where p.start < _now::timestamp and p.end > _now::timestamp 
                        and p.deleted_at is null
                        and p.law_id = _law.id 
                        into _period;

                        -- validacion de _form_disabled 
                        select * from public.period_oae po where po.period_id = _period.id and po.oae_id::text = _oae_id into _form_state;
                        if(_form_state.period_oae_state_id = 1) then
                            _form_disabled := false;
                        end if;
                        if(_rol_name in ('invitado_general','invitado_ministerial','invitado_institucional')) then
                            _form_disabled := true;
                        end if;
                        
                        -- validacion de _plan_disabled 
                        select * from public.period_plan pp where pp.period_id = _period.id and pp.oae_id::text = _oae_id into _plan_state;
                        if(_plan_state.period_oae_state_id = 1) then
                            _plan_disabled := false;
                        end if;
                        if(_rol_name in ('invitado_general','invitado_ministerial','invitado_institucional')) then
                            _plan_disabled := true;
                        end if;

                        -- validacion de _implement_disabled 
                        select * from public.period_plan pp where pp.period_id = _period.id and pp.oae_id::text = _oae_id into _implement_state;
                        if(_implement_state.period_oae_state_id = 1) then
                            _implement_disabled := false;
                        end if;
                        if(_rol_name in ('invitado_general','invitado_ministerial','invitado_institucional')) then
                            _implement_disabled := true;
                        end if;
                        
                    else
                        
                        select p.* from public."period" p 
                        where p.end < _now::timestamp and p.deleted_at is null
                        and p.law_id = _law.id  
                        order by p.start desc limit 1 into _period;
                    end if;

                    select * from public.oae o where o.id::text = _oae_id into _oae;

                    /* 
                        Bloque para period_oae (form) 
                    */
                    select
                        po.period_id, 
                        po.sent_at, 
                        po.period_oae_state_id, 
                        pos.name as period_oae_state_name 
                    from public.period_oae po 
                    join public.period_oae_state pos on pos.id = po.period_oae_state_id
                    where po.period_id = _period.id
                    and po.oae_id::text = _oae_id
                    into _period_form;

                    if (select count(1) from public.period_oae where oae_id::text = _oae_id and period_oae_state_id = 3) > 0 then
                        _first_form := false;
                    end if;
                            
                    /* 
                        Bloque para period_plan (plan) 
                    */
                    select
                        pp.period_id, 
                        pp.sent_at, 
                        pp.period_oae_state_id, 
                        pos.name as period_oae_state_name 
                    from public.period_plan pp 
                    join public.period_oae_state pos on pos.id = pp.period_oae_state_id
                    where pp.period_id = _period.id
                    and pp.oae_id::text = _oae_id
                    into _period_plan;

                    if (select count(1) from public.period_plan where oae_id::text = _oae_id and period_oae_state_id = 3) > 0 then
                        _first_plan := false;
                    end if;

                    /* 
                        Bloque para period_implementation (implementacion)
                    */
                    select
                        pt.period_id, 
                        pt.sent_at, 
                        pt.period_oae_state_id, 
                        pos.name as period_oae_state_name 
                    from public.period_implementation pt 
                    join public.period_oae_state pos on pos.id = pt.period_oae_state_id
                    where pt.period_id = _period.id
                    and pt.oae_id::text = _oae_id
                    into _period_implement;

                    if (select count(1) from public.period_implementation where oae_id::text = _oae_id and period_oae_state_id = 3) > 0 then
                        _first_implement := false;
                    end if;
                        
                    select EXTRACT(YEAR FROM now()) into _anio;

                    select * from plan.activities_milestones am where type_id = 2 and am.initiative_oae_id in (
                        select id from plan.initiatives_oaes io where oae_id::text = _oae_id
                    ) and EXTRACT(YEAR FROM am.end_date) = _anio order by update_at desc limit 1 
                    into _updated_implement;

                    select count(1) from plan.activities_milestones am where type_id = 2 and am.initiative_oae_id in (
                        select id from plan.initiatives_oaes io where oae_id::text = _oae_id
                    ) and EXTRACT(YEAR FROM am.end_date) = _anio
                    into _total_milestones;

                    select count(1) from plan.activities_milestones am where am.type_id = 2 and am.initiative_oae_id in (
                        select id from plan.initiatives_oaes io where oae_id::text = _oae_id
                    ) and am.completed is true and EXTRACT(YEAR FROM am.end_date) = _anio 
                    into _finalized_milestones ;

                    /* json de form */
                    select row_to_json(tb1) as data from 
                    (select 
                        _period_form.period_oae_state_id as form_state_id,
                        _period_form.period_oae_state_name as form_state_name,
                        _form_disabled as form_disabled,
                        _period_form.sent_at as form_sent_at,
                        _first_form as first_period
                    ) tb1 into _json_form;

                    /* json de plan */
                    select row_to_json(tb2) as data from 
                    (select 
                        _period_plan.period_oae_state_id as plan_state_id, 
                        _period_plan.period_oae_state_name as plan_state_name,
                        _plan_disabled as plan_disabled,
                        _period_plan.sent_at as plan_sent_at,
                        _first_plan as first_period
                    ) tb2 into _json_plan;

                    /* json de implement */
                    select row_to_json(tb3) as data from 
                    (select 
                        _period_implement.period_oae_state_id as implement_state_id, 
                        _period_implement.period_oae_state_name as implement_state_name,
                        _implement_disabled as implement_disabled,
                        _period_implement.sent_at as implement_sent_at,
                        _updated_implement.updated_by,
                        _updated_implement.update_at,
                        _anio as anio,
                        _total_milestones as total_milestones,
                        _finalized_milestones as finalized_milestones,
                        _first_implement as first_period
                    ) tb3 into _json_implement;

                    select row_to_json(tb) as data from 
                    (select 
                        _oae.id as oae_id,
                        _oae.codigo as oae_code,
                        _oae.descripcion oae_name,
                        _period.id as period_id,
                        _period."name" as period_name,
                        _period."start" as start_date,
                        _period."end" as end_date,
                        _period."stages" as stages,
                        _law.id as law_id,
                        _law.name as law_name,
                        _json_form as form,
                        _json_plan as plan,
                        _json_implement as implement 
                    ) tb into _result;

                    return _result;
                end if;
            exception
                when others then
                    _inssql = 'Server error detected in public.f_period_state: ' || SQLERRM || ';';
                    raise notice '%', _inssql::text;
                    return '{"code": 500, "des": "Error function"}'::json;
            end;
        $function$;
        """)


def downgrade():
    op.execute(""" DROP FUNCTION public.f_period_state(varchar, varchar, varchar, varchar); """)
