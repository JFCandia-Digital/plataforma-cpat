"""empty message

Revision ID: 55e539cba821
Revises: 94f88f31f88e
Create Date: 2025-04-03 11:18:34.584458

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '55e539cba821'
down_revision = '94f88f31f88e'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    DROP FUNCTION IF EXISTS public.f_actualiza_estado_periodo;

    CREATE OR REPLACE FUNCTION public.f_update_period_state(_oae_id character varying, _now character varying)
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
        -- SELECT * FROM public.f_actualiza_estado_periodo('eeb3fbe2-8e9a-42c4-aca2-3abb3a106ae9','2025-03-25 17:16:46.997603-03:00')
    begin
        SET datestyle='ISO, DMY';

        if ((select count(1) from public.oae o where o.id::text = _oae_id) < 1) then
            return '{}'::json;
        else
            select count(1) from "period" p where p.start < now() and p.end > now() and deleted_at is null 
            into _count;

            select * from oae o where o.id::text = _oae_id into _oae;

            if (_count > 0) then
                select p.*, l.name as law_name 
                from "period" p 
                join law l on l.id = p.law_id
                where p.start < now() and p.end > now() and p.deleted_at is null into _period;

                select count(1) from period_oae po 
                where po.period_id = _period.id 
                and po.oae_id = _oae.id 
                and deleted_at is null
                into _period_oae_length;

                if (_period_oae_length > 0) then
                    select * from period_oae po where deleted_at is null 
                    and po.period_id = _period.id 
                    and po.oae_id = _oae.id 
                    into _period_oae;

                    if (_period_oae.period_oae_state_id = 1) then
                        UPDATE public.period_oae SET period_oae_state_id=3, sent_at=_now::timestamp
                        where deleted_at is null 
                        and period_id = _period.id 
                        and oae_id = _oae.id;

                        _oae_disabled := true;
                    else
                        return '{}'::json;
                    end if;
                end if;
            else
                return '{}'::json;
            end if;

            select
                po.period_id, 
                po.sent_at, 
                po.period_oae_state_id, 
                pos.name as period_oae_state_name 
            from period_oae po 
            join period_oae_state pos on pos.id = po.period_oae_state_id
            where po.period_id = _period.id
            and po.oae_id = _oae.id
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
            _inssql = 'Severe error detected in f_update_period_state: ' || SQLERRM || ';';
            raise notice '%', _inssql::text;
            return '{}'::json;
    end;
    $function$;
    """)

def downgrade():
    op.execute("DROP FUNCTION IF EXISTS public.f_update_period_state(character varying, character varying);")