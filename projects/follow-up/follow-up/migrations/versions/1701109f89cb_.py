"""empty message

Revision ID: 1701109f89cb
Revises: f78f1a7d19ff
Create Date: 2026-01-22 15:35:31.657738

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '1701109f89cb'
down_revision = 'f78f1a7d19ff'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" 
            CREATE OR REPLACE FUNCTION public.f_get_progress_period(_period_id text, _law_id uuid)
             RETURNS json
             LANGUAGE plpgsql
            AS $function$
            declare
                _inssql varchar := '';
                _result JSON;
            begin
            SELECT json_agg(tb) FROM (
                select 
                    s."name" as subgroup,os.oae_id, o.codigo as oae_code, o.descripcion as oae_name,
                    (
                        SELECT json_agg(tb) FROM (
                            select po.*, pos.name as oae_state FROM public.period_oae po
                            join public.period_oae_state pos on po.period_oae_state_id = pos.id 
                            WHERE po.deleted_at IS NULL 
                            AND po.period_id = _period_id::uuid
                            and po.oae_id = os.oae_id
                            ORDER BY po."created_at"
                        ) tb
                    ) AS form,
                    (
                        SELECT json_agg(tb1) FROM (
                            select pp.*, pos.name as oae_state FROM public.period_plan pp 
                            join public.period_oae_state pos on pp.period_oae_state_id = pos.id
                            where pp.deleted_at IS NULL 
                            AND pp.period_id = _period_id::uuid
                            and pp.oae_id = os.oae_id
                            ORDER BY pp."created_at"
                        ) tb1
                    ) AS plan,
                    (
                        SELECT json_agg(tb2) FROM (
                            select pi.*, pos.name as oae_state FROM public.period_implementation pi 
                            join public.period_oae_state pos on pi.period_oae_state_id = pos.id
                            where pi.deleted_at IS NULL 
                            AND pi.period_id = _period_id::uuid
                            and pi.oae_id = os.oae_id
                            ORDER BY pi."created_at"
                        ) tb2
                    ) AS implement
                from public.oae_subgroup os 
                join public.subgroup s on s.id = os.subgroup_id 
                join public.oae o on o.id = os.oae_id 
                join public."period" p on p.law_id = s.law_id and p.id = _period_id::uuid
                where s.law_id = _law_id
                ) tb
            into _result;
            return _result;
            exception
                when others then
                    _inssql = 'Severe error detected in f_get_progress_period: ' || SQLERRM || ';';
                    raise notice '%', _inssql::text;
                    return '{}'::json;
            end;
            $function$;
        """)


def downgrade():
    op.execute(""" DROP FUNCTION public.f_get_progress_period(text, uuid); """)
