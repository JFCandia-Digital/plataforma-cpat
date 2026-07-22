"""empty message

Revision ID: f0511ec4cf7d
Revises: fa013a588e1b
Create Date: 2026-04-17 15:52:52.445676

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f0511ec4cf7d'
down_revision = 'fa013a588e1b'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE OR REPLACE FUNCTION plan.f_implement_status(_activity_id character varying)
         RETURNS integer
         LANGUAGE plpgsql
        AS $function$
        DECLARE
            _activity RECORD;
            _milestone RECORD;
            _activities RECORD;
            _milestones RECORD;
            _status_milestone bool := false;
            _count_t_act integer := 0;
            _count_c_act integer := 0;
            _count_t_mil integer := 0;
            _count_c_mil integer := 0;
            _inssql varchar := '';
            cursor1 refcursor;
            cursor2 refcursor;
            /*
            -- uno
            select * from plan.f_implement_status('dc34ad61-3c81-41a0-b492-9f56acf59b8a');
            select * from plan.f_implement_status('07d71f60-bfd9-42b6-be2d-42e1a5c05a04');
            -- multiple
            select * from plan.f_implement_status('ee55c25d-4ba6-4215-98b0-d4868917662a');
            -- no aplica
            select * from plan.f_implement_status('6418e173-29ee-4243-90f0-ba565cfa8c98');
            */
        BEGIN
            SET datestyle='ISO, DMY';

            select * from plan.activities_milestones where id = _activity_id::uuid and type_id = 1 into _activity;

            _inssql = 'select * from plan.activities_milestones where parent_id=''' || _activity.parent_id || ''' and type_id = 1 and initiative_oae_id = ''' || _activity.initiative_oae_id || '''';

            /* 
            *
                Validación de estado de Actividades de un Hito
            *
            */
            OPEN cursor1 FOR EXECUTE _inssql;
            FETCH cursor1 INTO _activities;
                WHILE FOUND LOOP
                    _count_t_act = (_count_t_act + 1);
                    IF (_activities.completed = true) THEN
                        _count_c_act = (_count_c_act + 1);
                    END IF;

                FETCH cursor1 INTO _activities;
            END LOOP;
            CLOSE cursor1;


            select * from plan.activities_milestones where label = _activity.parent_id 
            and type_id = 2 and initiative_oae_id = _activity.initiative_oae_id limit 1 
            into _milestone;

            /* RAISE NOTICE '_activity.initiative_oae_id: %', _activity.initiative_oae_id;
            RAISE NOTICE '_activity.parent_id: %', _activity.parent_id;
            RAISE NOTICE 'total act: %', _count_t_act;
            RAISE NOTICE 'total act completas: %', _count_c_act;
            RAISE NOTICE 'Hito id: %', _milestone.id;
            RAISE NOTICE 'Hito filename: %', _milestone.response->'filename';
            RAISE NOTICE 'Hito justification: %', _milestone.response->'justification'; */ 

            IF _milestone.not_applicable IS TRUE THEN
                IF
                    (LENGTH(_milestone.response->>'filename_notapplicable'::text) > 3) AND 
                    (LENGTH(_milestone.response->>'justification'::text) > 1) AND 
                    (LENGTH(_milestone.response->>'adequacy_status'::text)) > 0
                THEN
                    --RAISE NOTICE 'Hito no aplica completado';
                    UPDATE plan.activities_milestones SET completed=true WHERE id=_milestone.id;
                ELSE
                    --RAISE NOTICE 'Hito no aplica pendiente';
                    UPDATE plan.activities_milestones SET completed=false WHERE id=_milestone.id;
                END IF;
            ELSE
                /*
                *
                    Validación de estado de Hito (Hito Intermedio/Hito Final)
                *
                */
                IF (_count_t_act > 0) and (_count_t_act = _count_c_act)  THEN
                    IF _milestone.type_milestone = 'Final' THEN
                        IF(LENGTH(_milestone.response->>'filename'::text) > 3) AND (LENGTH(_milestone.response->>'justification'::text) > 1) THEN
                            --RAISE NOTICE 'Hito Final completado';
                            UPDATE plan.activities_milestones SET completed=true WHERE id=_milestone.id;
                        ELSE
                             --RAISE NOTICE 'Hito Intermedio completado';
                            UPDATE plan.activities_milestones SET completed=false WHERE id=_milestone.id;
                        END IF;
                    ELSE
                        UPDATE plan.activities_milestones SET completed=true WHERE id=_milestone.id;
                    END IF;
                END IF;
            END IF;

            _inssql = 'select * from plan.activities_milestones where type_id = 2 and initiative_oae_id = ''' || _activity.initiative_oae_id || '''';

            OPEN cursor2 FOR EXECUTE _inssql;
            FETCH cursor2 INTO _milestones;
                WHILE FOUND LOOP
                    _count_t_mil = (_count_t_mil + 1);
                    IF (_milestones.completed = true) THEN
                        _count_c_mil = (_count_c_mil + 1);
                    END IF;
                    --RAISE NOTICE '_milestones: %', _milestones;
                FETCH cursor2 INTO _milestones;
            END LOOP;
            CLOSE cursor2;

            --RAISE NOTICE 'total mil: %', _count_t_mil;
            --RAISE NOTICE 'total mil completas: %', _count_c_mil;

            IF (_count_t_mil > 0) and (_count_t_mil = _count_c_mil)  THEN
                --RAISE NOTICE 'Iniciativa completada %', _activity.initiative_oae_id;
                UPDATE plan.initiatives_oaes SET completed_single=true WHERE id=_activity.initiative_oae_id;
            END IF;

            RETURN 200;
        EXCEPTION
            WHEN OTHERS THEN
                _inssql := 'Error grave f_implement_status: ' || SQLERRM || ';';
                RAISE NOTICE '%', _inssql::text;
                RETURN 500;
        END;
        $function$;
        """)


def downgrade():
    pass
