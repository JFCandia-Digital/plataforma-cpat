"""

Revision ID: 5244b8a7a534
Revises: ee17fa180c06
Create Date: 2025-03-20 15:39:40.163832

"""
from alembic import op

# revision identifiers, used by Alembic.
revision = '5244b8a7a534'
down_revision = 'ee17fa180c06'
branch_labels = None
depends_on = None


# Alembic migration script

from alembic import op

def upgrade():
    op.execute("""
        CREATE OR REPLACE FUNCTION public.f_estado_periodo(_oae_id character varying)
        RETURNS SETOF public.t_estado_periodo
        LANGUAGE plpgsql
        AS $function$
        declare
            varReturn public.t_estado_periodo;
            _period_state RECORD;    
            _period RECORD;
            _period_oae RECORD;
            _oae RECORD;
            _inssql varchar := '';
            _count integer := 0;
            _period_oae_length integer := 0;
            _oae_enabled boolean := false;
            _result JSON;
            cursor1 refcursor;

        begin
            SET datestyle='ISO, DMY';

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
                        _oae_enabled := true;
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

            varReturn.oae_id := _oae.id; 
            varReturn.oae_code := _oae.codigo;
            varReturn.oae_name := _oae.descripcion;
            varReturn.period_id := _period.id;
            varReturn.period_name := _period."name";
            varReturn.start_date := _period."start";
            varReturn.end_date := _period."end";
            varReturn.law_id := _period.law_id;
            varReturn.law_name := _period.law_name;
            varReturn.sent_at := _period_state.sent_at;
            varReturn.oae_enabled := _oae_enabled;
            varReturn.period_oae_state_id := _period_state.period_oae_state_id;
            varReturn.period_oae_state_name := _period_state.period_oae_state_name;

            return next varReturn;
        exception
            when others then
                _inssql = 'Error grave f_estado_periodo: ' || SQLERRM || ';';
                raise notice '%', _inssql::text;

                return next varReturn;
        end;
        $function$;
    """)


def downgrade():
    op.execute("DROP FUNCTION IF EXISTS public.f_estado_periodo;")
