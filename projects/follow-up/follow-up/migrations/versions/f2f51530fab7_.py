"""empty message

Revision ID: f2f51530fab7
Revises: 400fd41aa762
Create Date: 2025-12-01 16:10:29.358761

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = 'f2f51530fab7'
down_revision = '400fd41aa762'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE OR REPLACE FUNCTION history.f_registry_forms_history(_law_id character varying, _period_id character varying)
         RETURNS integer
         LANGUAGE plpgsql
        AS $function$
                declare
                    _law RECORD;    
                    _period RECORD;
                    _period_oae RECORD;
                    _oae RECORD;
                    _subgroup_oae RECORD;
                    _initiative_json json;
                    _initiative RECORD;
                    _form RECORD;
                    _form_metadata json;
                    _inssql varchar := '';
                    _grosql varchar := '';
                    _forsql varchar := '';
                    _form_id varchar := '';
                    _count integer := 0;
                    _count_responses integer := 0;
                    _count_period integer := 0;
                    cursor1 refcursor;
                    cursor2 refcursor;
                    cursor3 refcursor;
                begin
                    SET datestyle='ISO, DMY';
                
                    -- Verificar si el periodo pertenece a la agenda
                    if((select count(1) from public."period" p where p.deleted_at is null and p.law_id::text = _law_id and p.id::text = _period_id) = 0) then
                        return 404;
                    end if;
                
                    -- Buscar la información del periodo y agenda
                    select p.law_id, l.name as law_name, p.id as period_id, p.name as period_name 
                    from public."period" p  
                    join public."law" l on l.id = p.law_id
                    where 
                        l.deleted_at is null 
                        and p.deleted_at is null
                        and p.law_id::text = _law_id
                        and p.id::text = _period_id
                    into _period;
                
                    -- Buscar las iniciativas activas de la agenda
                    _inssql = 'select i.* from public.initiative i where i.law_id::text = ''' || _period.law_id || ''' and deleted_at is null';
                    open cursor1 for execute _inssql;
                    fetch cursor1 into _initiative;
                    while found loop
                        -- Armar el objeto de agenda para insertar en la tabla de respaldo
                        SELECT row_to_json(tb) into _initiative_json
                        from (
                            select 
                                i.id as initiative_id, i."name" as initiative_name, i.clase as initiative_clase, i."type" as initiative_type,
                                (select a.id from axis a where i.axis_id = a.id and deleted_at is null limit 1) as axis_id,
                                (select a."name" from axis a where i.axis_id = a.id and deleted_at is null limit 1) as axis_name,
                                (select p.id from phase p where i.id = p.initiative_id and deleted_at is null limit 1) as phase_id,
                                (select p."name" from phase p where i.id = p.initiative_id and deleted_at is null limit 1) as phase_name
                            from public.initiative i 
                            where i.law_id = _period.law_id
                            and i.id = _initiative.id
                            and deleted_at is null
                        ) tb;
                
                        -- Buscar todos los formularios de la iniciativa
                        _forsql = 'select ff.id, ff.initiative_id from public.form ff where ff.initiative_id = ''' || _initiative.id || ''' and ff.deleted_at is null;';
                        open cursor2 for execute _forsql;
                        fetch cursor2 into _form;
                        while found loop
                            -- Buscar los subgrupos de oae
                            _grosql = '
                                select 
                                    os.oae_id, os.subgroup_id, fs.form_id 
                                from public.form_subgroup fs
                                join public.subgroup ss on ss.id = fs.subgroup_id 
                                join public.oae_subgroup os on os.subgroup_id = ss.id
                                where fs.form_id = ''' || _form.id ||'''
                                    and ss.law_id = ''' || _period.law_id ||'''
                                    and fs.deleted_at is null 
                                    and ss.deleted_at is null 
                                    and os.deleted_at is null
                                group by 
                                    os.oae_id, os.subgroup_id, fs.form_id';
                
                            open cursor3 for execute _grosql;
                            fetch cursor3 into _subgroup_oae;
                            while found loop
                                -- Buscar información de la oae
                                select o.id, o.codigo, o.descripcion from public.oae o 
                                where id = _subgroup_oae.oae_id and o.deleted_at is null limit 1
                                into _oae;  
                
                                -- Verificar si la oae ha respondido el formulario
                                select count(1) from responses 
                                where oae_id = _oae.id 
                                and question_id in (
                                    select q.id from public.question q
                                    where section_id in (
                                        select s.id from public."section" s 
                                        where s.form_id = _form.id 
                                        and s.deleted_at is null
                                    )
                                    and q.deleted_at is null
                                ) 
                                into _count_responses;
                
                                -- Verificar si ya existe información en la tabla de respuestas previas
                                select count(1) from history.forms_history
                                where deleted_at is null 
                                and law_id = _period.law_id 
                                and period_id = _period.period_id 
                                and oae_id = _oae.id
                                and form_id = _form.id
                                into _count;
                
                                -- Registrar si tiene respuesta y no tiene respuestas anteriores
                                if((_count_responses > 0) and (_count = 0)) then
                                    -- Armar el objeto del campo metadata
                                    SELECT row_to_json(tb1) into _form_metadata
                                    from (
                                        select 
                                            ff.id, ff."name", ff.threshold_1, ff.threshold_2, ff.initiative_id, 
                                            i."name" as initiative_name, fow.weighing,
                                            (
                                                select json_agg(tb2) from (
                                                    select 
                                                        s.id, s."name", s.form_id, s.description, s."sequence",
                                                        (
                                                            select json_agg(tb3) from (
                                                                select
                                                                    q.id, q."text", q."type", q.section_id, q.description, 
                                                                    q."label", q.component, q.type_index, q."sequence", 
                                                                    q.denominator_header, q.denominator_description, 
                                                                    q.numerator_header, q.numerator_description,
                                                                    (
                                                                        select json_agg(tb4) from (
                                                                            select 
                                                                                 itq.question_id, it.id as item_id, it."label", it."value", 
                                                                                 it."sequence"
                                                                            from public.item it
                                                                            join public.items_questions itq on it.id = itq.item_id
                                                                            where it.deleted_at is null and itq.deleted_at is null
                                                                            and itq.question_id = q.id
                                                                        ) tb4
                                                                    ) as items,
                                                                    (
                                                                        select json_agg(tb5) from (
                                                                            select
                                                                                rp.id, rp.question_id, rp.oae_id, rp.item_id, rp.metadata, 
                                                                                rp.index_question, rp.weighing
                                                                            from public.responses rp
                                                                            where rp.deleted_at is null and rp.question_id = q.id
                                                                            and rp.oae_id = _oae.id
                                                                        ) tb5
                                                                    ) as responses
                                                                from public.question q
                                                                where q.deleted_at is null and q.section_id = s.id
                                                            ) tb3
                                                        ) as questions 
                                                    from public."section" s 
                                                    where s.deleted_at is null and s.form_id = ff.id 
                                                ) tb2
                                            ) as sections
                                        from public.form ff
                                        join public.initiative i on i.id = ff.initiative_id
                                        left join public.form_oae_weighing fow on ff.id = fow.form_id and fow.oae_id = _oae.id
                                        where ff.deleted_at is null and ff.initiative_id = _initiative.id
                                    ) tb1;
                
                                    select * from public.period_oae where oae_id = _oae.id and period_id = _period.period_id into _period_oae;
                
                                    --raise notice 'Antes del insert: %', _form_metadata;
                                    -- Insertar el respaldo del periodo anterior
                                    INSERT INTO history.forms_history(
                                        id, law_id, law_name, period_id, period_name, period_sent_at,
                                        oae_id, oae_code, oae_name, 
                                        form_id, law_metadata, form_metadata, 
                                        active, created_at, update_at
                                    )
                                    VALUES(
                                        gen_random_uuid(), _period.law_id, _period.law_name, _period.period_id, _period.period_name, _period_oae.sent_at,
                                        _oae.id, _oae.codigo, _oae.descripcion, 
                                        _form.id, _initiative_json, _form_metadata, 
                                        true, now(), now()
                                    );
                                end if;
                            fetch cursor3 into _subgroup_oae;
                            end loop;
                            close cursor3;
                
                        fetch cursor2 into _form;
                        end loop;
                        close cursor2;
                
                    fetch cursor1 into _initiative;
                    end loop;
                    close cursor1;
                
                    return 200;
                exception
                    when others then
                        _inssql = 'Error grave f_registry_forms_history: ' || SQLERRM || ';';
                        raise notice '%', _inssql::text;
                        return 500;
                end;
                $function$;
        """)


def downgrade():
    op.execute(""" DROP FUNCTION IF EXISTS history.f_registry_forms_history(_law_id character varying, _period_id character varying) """)

