"""empty message

Revision ID: 26c31a29622d
Revises: 572929621e73
Create Date: 2025-09-15 14:55:19.614732

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '26c31a29622d'
down_revision = '572929621e73'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    CREATE OR REPLACE FUNCTION public.f_update_plan_state(
        _oae_id character varying, 
        _now character varying
    )
    RETURNS integer
    LANGUAGE plpgsql
    AS $function$
    declare
        _period_state RECORD;
        _plan_state RECORD;
        _period RECORD;
        _period_oae RECORD;
        _oae RECORD;
        _inssql varchar := '';
        _count integer := 0;
        _period_oae_length integer := 0;
        _oae_disabled boolean := true;
        _plan_disabled boolean := true;
        _result JSON;
    begin
        SET datestyle='ISO, DMY';

        if ((select count(1) from public.oae o where o.id::text = _oae_id) < 1) then
            return 404;
        else
            select count(1) from "period" p 
            where p.start < _now::timestamp and p.end > _now::timestamp and deleted_at is null 
            into _count;

            select * from oae o where o.id::text = _oae_id into _oae;

            if (_count > 0) then
                select p.*, l.name as law_name 
                from "period" p 
                join law l on l.id = p.law_id
                where p.start < _now::timestamp and p.end > _now::timestamp and p.deleted_at is null 
                into _period;

                select count(1) from period_plan po 
                where po.period_id = _period.id 
                and po.oae_id = _oae.id 
                and deleted_at is null
                into _period_oae_length;

                if (_period_oae_length > 0) then
                    select * from period_plan po 
                    where deleted_at is null 
                    and po.period_id = _period.id 
                    and po.oae_id = _oae.id 
                    into _period_oae;

                    if (_period_oae.period_oae_state_id = 1) then
                        UPDATE public.period_plan 
                        SET period_oae_state_id = 3, sent_at = _now::timestamp
                        where deleted_at is null 
                        and period_id = _period.id 
                        and oae_id = _oae.id;

                        _oae_disabled := true;
                    else
                        return 404;
                    end if;
                end if;
            else
                return 404;
            end if;

            return 200;
        end if;
    exception
        when others then
            _inssql = 'Severe error detected in f_update_plan_state: ' || SQLERRM || ';';
            raise notice 'Error: %', _inssql::text;
            return 500;
    end;
    $function$;
    """)


def downgrade():
    op.execute("""
    DROP FUNCTION IF EXISTS public.f_update_plan_state(character varying, character varying);
    """)