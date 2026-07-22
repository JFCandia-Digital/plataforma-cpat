"""empty message

Revision ID: 1cd892187920
Revises: 0d7336c9ecea
Create Date: 2026-01-16 18:31:16.464570

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '1cd892187920'
down_revision = '0d7336c9ecea'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""  
        CREATE OR REPLACE FUNCTION public.get_law_full(user_id text DEFAULT NULL::text, law_id uuid DEFAULT NULL::uuid)
         RETURNS json
         LANGUAGE plpgsql
        AS $function$
        declare
            _inssql varchar := '';
            _result JSON;
        begin
            SET datestyle='ISO, DMY';
              
            SELECT json_agg(tb) FROM (
                    select l.*, 
                    (
                        SELECT json_agg(tb2) FROM (
                            select a.*,
                            (
                                SELECT json_agg(tb3) FROM (
                                    select ii.id, ii.name, ii.description 
                                    FROM public.initiative ii 
                                    WHERE ii.deleted_at IS NULL 
                                    AND ii.axis_id = a.id
                                    ORDER BY ii."created_at"
                                ) tb3 
                            ) AS initiative
                            FROM public.axis a 
                            WHERE a.deleted_at IS NULL 
                            AND a.law_id = l.id
                            ORDER BY a."created_at"
                        ) tb2 
                    ) AS axis,
                    (
                        SELECT json_agg(tb4) FROM (
                            select i.*, aa.id axis_id, aa."name" axis_name, aa.description as axis_descripcion,
                            (
                                SELECT json_agg(tb5) FROM (
                                    select ff.* 
                                    FROM public.form ff 
                                    WHERE ff.deleted_at IS NULL 
                                    AND ff.initiative_id = i.id
                                    ORDER BY ff."sequence"
                                ) tb5 
                            ) AS form,
                            (
                                SELECT json_agg(tb9) FROM (
                                    select pph.* 
                                    FROM public.phase pph 
                                    WHERE pph.deleted_at IS NULL 
                                    AND pph.initiative_id = i.id
                                    ORDER BY pph."created_at"
                                ) tb9                       
                            ) AS phase
                            FROM public.initiative i
                            left join public.axis aa on i.axis_id = aa.id 
                            WHERE i.deleted_at IS NULL 
                            AND i.law_id = l.id
                            ORDER BY i."created_at"
                        ) tb4 
                    ) AS initiative,
                    (
                        SELECT json_agg(tb6) FROM (
                            select p.* 
                            FROM public."period" p
                            WHERE p.deleted_at IS NULL 
                            AND p.law_id = l.id
                            ORDER BY p."start" DESC
                        ) tb6 
                    ) AS periods,
                    (
                        SELECT json_agg(tb7) FROM (
                            select pp.*, iii.name as initiative_name, iii.description as initiative_description,
                            (
                                SELECT json_agg(tb8) FROM (
                                    select aaa.id, aaa.name, aaa.description from public.axis_phase ap 
                                    left join axis aaa on aaa.id = ap.axis_id 
                                    where ap.deleted_at is NULL
                                ) tb8 
                            ) AS axis
                            FROM public."phase" pp
                            left join public.initiative iii on pp.initiative_id = iii.id 
                            where  pp.deleted_at IS NULL 
                            AND pp.law_id = l.id
                            ORDER BY pp."created_at"
                        ) tb7 
                    ) AS phase,
                    (
                        SELECT json_agg(tb10) FROM (
                            select pfr.*, pif.name as initiative 
                            FROM public.initiative pif 
                            join public.form pfr on pif.id = pfr.initiative_id  
                            WHERE pfr.deleted_at IS null
                            and pif.deleted_at IS NULL
                            AND pfr.initiative_id = pif.id
                            and pif.law_id = l.id 
                            ORDER BY pfr."sequence"
                        ) tb10 
                    ) AS form,
                    (
                        SELECT json_agg(tb11) FROM (
                            select * FROM subgroup ss
                            WHERE ss.deleted_at IS null
                            and ss.law_id = l.id 
                            ORDER BY ss."created_at"
                        ) tb11 
                    ) AS "subgroups"
                    FROM public.law l 
                    WHERE l.deleted_at IS NULL
                    AND (law_id IS NULL OR l.id = law_id)
                    AND (
                        user_id IS NULL
                        OR l.users @> to_jsonb(ARRAY[user_id]::text[])
                    )
                ) tb 
                into _result;
              
                return _result;

        exception
            when others then
                _inssql = 'Severe error detected in get_law_full: ' || SQLERRM || ';';
                raise notice '%', _inssql::text;
                return '{}'::json;
        end;
        $function$
        ;

        """)


def downgrade():
    op.execute(""" DROP FUNCTION public.get_law_full(text, uuid); """)
