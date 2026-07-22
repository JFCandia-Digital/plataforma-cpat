"""empty message

Revision ID: 8d4586ab619b
Revises: 61e5906f947f
Create Date: 2025-03-25 09:55:45.242408

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '8d4586ab619b'
down_revision = '61e5906f947f'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    -- Se elimina la función si existe
    DROP FUNCTION IF EXISTS public.f_estado_periodo(varchar);

    -- Se elimina el tipo si existe
    DROP TYPE IF EXISTS public.t_estado_periodo;

    -- Se crea nuevamente la función
    CREATE OR REPLACE FUNCTION public.f_estado_periodo(_oae_id character varying)
    RETURNS json
    LANGUAGE plpgsql
    AS $function$
        declare
            _period_state RECORD;
            _period RECORD;
            _period_oae RECORD;
            _oae RECORD;
            _inssql varchar := '';
            _count integer := 0;
            _period_oae_length integer := 0;
            _oae_disabled boolean := true;
            _result JSON;
        begin
            SET datestyle='ISO, DMY';

            if((select count(1) from public.oae o where o.id::text = _oae_id) < 1) then
                return '{}'::json;
            else
                select count(1) from "period" p where p.start < now() and p.end > now() and deleted_at is null 
                into _count;

                if(_count > 0) then
                    select p.*, l.name as law_name 
                    from "period" p 
                    join law l on l.id = p.law_id
                    where p.start < now() and p.end > now() and p.deleted_at is null into _period;

                    select count(1) from period_oae po 
                    where po.period_id = _period.id 
                    and po.oae_id::text = _oae_id 
                    and deleted_at is null
                    into _period_oae_length;

                    if(_period_oae_length > 0) then
                        select * from period_oae po where deleted_at is null 
                        and po.period_id = _period.id 
                        and po.oae_id::text = _oae_id 
                        into _period_oae;

                        if(_period_oae.period_oae_state_id = 1) then
                            _oae_disabled := false;
                        end if;
                    end if;
                else
                    select p.*, l.name as law_name 
                    from "period" p 
                    join law l on l.id = p.law_id
                    where p.end < now() and p.deleted_at is null 
                    order by p.start desc limit 1 into _period;
                end if;

                select * from oae o where o.id::text = _oae_id into _oae;

                select
                    po.period_id, 
                    po.sent_at, 
                    po.period_oae_state_id, 
                    pos.name as period_oae_state_name 
                from period_oae po 
                join period_oae_state pos on pos.id = po.period_oae_state_id
                where po.id = _period.id
                and po.oae_id::text = _oae_id
                into _period_state;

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
                    _period_state.period_oae_state_name as period_oae_state_name
                )tb into _result;

                return _result;
            end if;
        exception
            when others then
                _inssql = 'Error grave f_estado_periodo: ' || SQLERRM || ';';
                raise notice '%', _inssql::text;
                return '{}'::json;
        end;
    $function$;
    """)


def downgrade():
    op.execute("""
    -- Se elimina la función en caso de hacer rollback
    DROP FUNCTION IF EXISTS public.f_estado_periodo(varchar);

    -- Se elimina el tipo en caso de hacer rollback
    DROP TYPE IF EXISTS public.t_estado_periodo;
    """)
