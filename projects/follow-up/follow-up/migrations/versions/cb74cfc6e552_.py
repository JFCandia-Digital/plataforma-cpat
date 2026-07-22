"""empty message

Revision ID: cb74cfc6e552
Revises: 486cfa53740c
Create Date: 2025-09-15 13:01:46.126188

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = 'cb74cfc6e552'
down_revision = '486cfa53740c'
branch_labels = None
depends_on = None


def upgrade():

    op.execute("""DROP FUNCTION IF EXISTS public.f_period_state(character varying, character varying, character varying);""")

    op.execute("""
    CREATE OR REPLACE FUNCTION public.f_period_state(
        _oae_id character varying, 
        _rol_name character varying, 
        _now character varying
    )
    RETURNS json
    LANGUAGE plpgsql
    AS $function$
        declare
            _period_state RECORD;
            _plan_state RECORD;
            _period RECORD;
            _period_oae RECORD;
            _period_plan RECORD;
            _oae RECORD;
            _inssql varchar := '';
            _count integer := 0;
            _period_oae_length integer := 0;
            _period_plan_length integer := 0;
            _oae_disabled boolean := true;
            _plan_disabled boolean := true;
            _result JSON;
        begin
            SET datestyle='ISO, DMY';

            if((select count(1) from public.oae o where o.id::text = _oae_id) < 1) then
                return '{}'::json;

            else
                select count(1) from public."period" p where p.start < _now::timestamp and p.end > _now::timestamp and deleted_at is null 
                into _count;

                if(_count > 0) then
                    select p.*, l.name as law_name 
                    from public."period" p 
                    join public.law l on l.id = p.law_id
                    where p.start < _now::timestamp and p.end > _now::timestamp and p.deleted_at is null 
                    into _period;

                    select * from public.period_oae po where deleted_at is null 
                    and po.period_id = _period.id 
                    and po.oae_id::text = _oae_id 
                    into _period_oae;

                    if(_period_oae.period_oae_state_id = 1) then
                        _oae_disabled := false;
                    end if;
                    if(_rol_name in ('invitado_general','invitado_ministerial','invitado_institucional')) then
                        _oae_disabled := true;
                    end if;

                    select * from public.period_plan pp where deleted_at is null 
                    and pp.period_id = _period.id 
                    and pp.oae_id::text = _oae_id 
                    into _period_plan;

                    if(_period_plan.period_oae_state_id = 1) then
                        _plan_disabled := false;
                    end if;
                    if(_rol_name in ('invitado_general','invitado_ministerial','invitado_institucional')) then
                        _plan_disabled := true;
                    end if;

                else
                    select p.*, l.name as law_name 
                    from public."period" p 
                    join public.law l on l.id = p.law_id
                    where p.end < _now::timestamp and p.deleted_at is null 
                    order by p.start desc limit 1 into _period;
                end if;

                select * from public.oae o where o.id::text = _oae_id into _oae;

                select
                    po.period_id, 
                    po.sent_at, 
                    po.period_oae_state_id, 
                    pos.name as period_oae_state_name 
                from public.period_oae po 
                join public.period_oae_state pos on pos.id = po.period_oae_state_id
                where po.period_id = _period.id
                and po.oae_id::text = _oae_id
                into _period_state;

                select
                    po.period_id, 
                    po.sent_at, 
                    po.period_oae_state_id, 
                    pos.name as period_oae_state_name 
                from public.period_plan po 
                join public.period_oae_state pos on pos.id = po.period_oae_state_id
                where po.period_id = _period.id
                and po.oae_id::text = _oae_id
                into _plan_state;

                select row_to_json(tb) as data from 
                (select 
                    _oae.id as oae_id,
                    _oae.codigo as oae_code,
                    _oae.descripcion oae_name,
                    _period.id as period_id,
                    _period."name" as period_name,
                    _period."start" as start_date,
                    _period."end" as end_date,
                    _period.law_id as law_id,
                    _period.law_name as law_name,
                    _period_state.sent_at as sent_at,
                    _oae_disabled as oae_disabled,
                    _period_state.period_oae_state_id as period_oae_state_id,
                    _period_state.period_oae_state_name as period_oae_state_name,
                    _plan_disabled as plan_disabled,
                    _plan_state.sent_at as plan_sent_at,
                    _plan_state.period_oae_state_id as plan_state_id, 
                    _plan_state.period_oae_state_name as plan_state_name
                ) tb into _result;

                return _result;
            end if;
        exception
            when others then
                _inssql = 'Severe error detected in f_period_state: ' || SQLERRM || ';';
                raise notice '%', _inssql::text;
                return '{}'::json;
        end;
    $function$;
    """)


def downgrade():
    op.execute("""
    DROP FUNCTION IF EXISTS public.f_period_state(character varying, character varying, character varying);
    """)
