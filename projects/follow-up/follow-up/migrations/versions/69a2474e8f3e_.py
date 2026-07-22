"""empty message

Revision ID: 69a2474e8f3e
Revises: ac8d52d22573
Create Date: 2026-01-21 10:30:17.472087

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '69a2474e8f3e'
down_revision = 'ac8d52d22573'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE OR REPLACE FUNCTION public.f_form_details(_now character varying, _oae_id character varying DEFAULT NULL::character varying)
         RETURNS SETOF t_form_details
         LANGUAGE plpgsql
        AS $function$
                    DECLARE
                        varReturn public.t_form_details;
                        _forms RECORD;
                        _oaes RECORD;
                        _questions RECORD;
                        _responses RECORD;
                        _period RECORD;
                    
                        _count_q integer;
                        _count_r integer;
                        _count_alt integer;
                        _inssql varchar := '';
                        _weisql varchar := '';
                        _ressql varchar := '';
                        cursor1 refcursor;
                        cursor2 refcursor;
                        cursor3 refcursor;
                        -- Ejemplo para invocar la función
                        --select * from public.f_form_details('2025-04-01 13:01:42')  
                        --select * from public.f_form_details('2025-04-09 13:01:42','87bf4b0e-954d-46b5-8759-db27e33a98ef')
                    BEGIN
                        SET datestyle='ISO, DMY';
                    
                        _inssql := 'select
                            ll.id as law_id, 
                            ll.name as law_name, 
                            ll.description as law_description, 
                            ll.users as law_admin,
                            ii."name" as initiative_name, 
                            ii.description as initiative_description, 
                            ii.clase as initiative_clase, 
                            ii."type" as initiative_type,
                            aa.id as axis_id, 
                            aa.name as axis_name,
                            aa.description as axis_description,
                            ff.id as form_id, 
                            ff."name" as form_name, 
                            ff.description as form_description, 
                            ff.initiative_id, 
                            ff.threshold_1, 
                            ff.threshold_2, 
                            ff.published,
                            fow.weighing,
                            fow.update_at,
                            fow.updated_by,
                            o.id as oae_id,
                            o.codigo as oae_codigo,
                            o.descripcion as oae_name,
                            o.codigo_oae as id_codificador,
                            ss.id as subgroup_id,
                            ss.name as subgroup_name
                        from public.form ff
                        join public.initiative ii on ff.initiative_id = ii.id and ii.deleted_at is null
                        join form_subgroup fs2 on ff.id = fs2.form_id
                        join public.subgroup ss on fs2.subgroup_id = ss.id
                        join oae_subgroup os on ss.id = os.subgroup_id and os.deleted_at is null
                        join oae o on os.oae_id = o.id and o.deleted_at is null
                        left join form_oae_weighing fow on os.oae_id = fow.oae_id and fow.form_id = ff.id and fow.deleted_at is null
                        join public.law ll on ll.id = ss.law_id and ll.deleted_at is null
                        left join public.axis aa on ii.axis_id = aa.id and aa.deleted_at is null
                        where ss.deleted_at is null and ff.deleted_at is null ';
                    
                        -- Agregar filtro por oae_id 
                        IF _oae_id IS NOT NULL THEN
                            _inssql := _inssql || ' and os.oae_id = ''' || _oae_id || '''';  
                        END IF;
                    
                        _inssql := _inssql || ' order by ff.sequence asc';
                    
                        select p.* from public."period" p where p.start < _now::timestamp and p.end > _now::timestamp and p.deleted_at is null 
                        into _period;
                    
                        OPEN cursor1 FOR EXECUTE _inssql;
                        FETCH cursor1 INTO _forms;
                        WHILE FOUND LOOP
                    
                  RAISE NOTICE 'Form: %', _forms;

                            varReturn := NULL;
                            _count_q := 0;
                            _count_r := 0;
                    
                            _ressql = 'select q.* from public."section" s 
                            join public.question q on q.section_id = s.id 
                            where s.form_id = ''' || _forms.form_id || '''
                            and s.deleted_at is null 
                            and q.deleted_at is null';
                    
                            OPEN cursor3 FOR EXECUTE _ressql;
                            FETCH cursor3 INTO _questions;
                            WHILE FOUND LOOP
                                _count_q := (_count_q + 1);
                    
                                if _questions."type" = 'Numeric' then
                    
                                    select count(1) from responses r 
                                    where r.question_id = _questions.id
                                    and r.oae_id = _forms.oae_id
                                    and r.metadata->>'denominator_response' is not null 
                                    and r.metadata->>'numerator_response' is not null
                                    and r.deleted_at is null
                                    into _count_alt;
                    
                                else
                    
                                    select count(1) from responses r 
                                    where r.question_id = _questions.id
                                    and r.oae_id = _forms.oae_id
                                    and r.metadata->>'text_response' is not null 
                                    and r.deleted_at is null
                                    into _count_alt;
                    
                                end if;
                    
                                if _count_alt > 0 THEN
                                    _count_r = (_count_r + 1); 
                                end if;
                    
                            FETCH cursor3 INTO _questions;
                            END LOOP;
                            CLOSE cursor3;

                    
                            varReturn.law_id := _forms.law_id;
                            varReturn.law_name := _forms.law_name;
                            varReturn.law_description := _forms.law_description;
                            varReturn.law_admin := _forms.law_admin;
                            varReturn.initiative_name := _forms.initiative_name;
                            varReturn.initiative_description := _forms.initiative_description;
                            varReturn.initiative_clase := _forms.initiative_clase;
                            varReturn.initiative_type := _forms.initiative_type;
                            varReturn.axis_id := _forms.axis_id;
                            varReturn.axis_name := _forms.axis_name;
                            varReturn.axis_description := _forms.axis_description;
                            varReturn.form_id := _forms.form_id;
                            varReturn.form_name := _forms.form_name;
                            varReturn.form_description := _forms.form_description;
                            varReturn.form_edit_date := _forms.update_at;
                            varReturn.form_edit_user_id := _forms.updated_by->>'user_id';
                            varReturn.form_edit_user_name := _forms.updated_by->>'user_name';
                            varReturn.initiative_id := _forms.initiative_id;
                            varReturn.threshold_1 := _forms.threshold_1;
                            varReturn.threshold_2 := _forms.threshold_2;
                            varReturn.published := _forms.published;
                            varReturn.oae_id := _forms.oae_id;
                            varReturn.oae_name := _forms.oae_name;
                            varReturn.oae_codigo := _forms.oae_codigo;
                            varReturn.weighing := _forms.weighing;
                            varReturn.period_id := _period.id;
                            varReturn.period_name := _period."name";
                            varReturn.period_start := _period."start";
                            varReturn.period_end := _period."end";
                    
                            case
                                WHEN _forms.weighing >= 100 THEN 
                                    varReturn.progress := 'Completado';                     
                                WHEN _forms.weighing < 100 THEN 
                                    varReturn.progress := 'Pendiente';
                                ELSE 
                                    varReturn.progress := 'Por comenzar';
                            end case;
                            varReturn.step_by_step := _count_r || ' / ' || _count_q;
                    
                            RETURN NEXT varReturn;
                    
                        FETCH cursor1 INTO _forms;
                        END LOOP;
                        CLOSE cursor1;
                    
                    EXCEPTION
                        WHEN OTHERS THEN
                            _inssql := 'Error grave f_form_details: ' || SQLERRM || ';';
                            RAISE NOTICE '%', _inssql::text;
                    
                            RETURN NEXT varReturn;
                    END;
                $function$;
        """)


def downgrade():
    op.execute(""" DROP FUNCTION IF EXISTS public.f_form_details(varchar, varchar, varchar); """)

