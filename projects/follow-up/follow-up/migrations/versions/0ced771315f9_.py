"""empty message

Revision ID: 0ced771315f9
Revises: f24a28d70a43
Create Date: 2026-04-01 19:27:25.382686

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0ced771315f9'
down_revision = 'f24a28d70a43'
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

            -- multiple
            select * from plan.f_implement_status('ee55c25d-4ba6-4215-98b0-d4868917662a');

            */
        BEGIN
            SET datestyle='ISO, DMY';

            select * from plan.activities_milestones where id = _activity_id::uuid and type_id = 1 into _activity;

        /*    RAISE NOTICE '_activity: %', _activity;
            RAISE NOTICE '_activity.initiative_oae_id: %', _activity.initiative_oae_id;
            RAISE NOTICE '_activity.label: %', _activity.label;
            RAISE NOTICE '_activity.parent_id: %', _activity.parent_id; */

            _inssql = 'select * from plan.activities_milestones where parent_id=''' || _activity.parent_id || ''' and type_id = 1 and initiative_oae_id = ''' || _activity.initiative_oae_id || '''';

            --RAISE NOTICE '_inssql: %', _inssql;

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

                    --RAISE NOTICE '_activities: %', _activities;

                FETCH cursor1 INTO _activities;
            END LOOP;
            CLOSE cursor1;


            select * from plan.activities_milestones where label = _activity.parent_id and type_id = 2 and initiative_oae_id = _activity.initiative_oae_id limit 1 into _milestone;

            /* RAISE NOTICE '_count_t_act: %', _count_t_act;
            RAISE NOTICE '_count_c_act: %', _count_c_act;
            RAISE NOTICE 'Hito id: %', _milestone.id;
            RAISE NOTICE 'Hito filename: %', _milestone.response->'filename';
            RAISE NOTICE 'Hito justification: %', _milestone.response->'justification'; */

            /* 
            *
                Validación de estado de Hito (Hito Intermedio/Hito Final)
            *
            */
            IF (_count_t_act > 0) and (_count_t_act = _count_c_act)  THEN
                IF _milestone.type_milestone = 'Final' THEN
                    IF(LENGTH(_milestone.response->>'filename'::text) > 3) AND (LENGTH(_milestone.response->>'justification'::text) > 3) THEN
                        RAISE NOTICE 'Hito completado';
                        UPDATE plan.activities_milestones SET completed=true WHERE id=_milestone.id;
                    ELSE
                        UPDATE plan.activities_milestones SET completed=false WHERE id=_milestone.id;
                    END IF;
                ELSE
                    UPDATE plan.activities_milestones SET completed=true WHERE id=_milestone.id;
                END IF;
            END IF;

            _inssql = 'select * from plan.activities_milestones where type_id = 2 and initiative_oae_id = ''' || _activity.initiative_oae_id || '''';

            --RAISE NOTICE '_inssql: %', _inssql;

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

            --RAISE NOTICE '_count_t_mil: %', _count_t_mil;
            --RAISE NOTICE '_count_c_mil: %', _count_c_mil;

            IF (_count_t_mil > 0) and (_count_t_mil = _count_c_mil)  THEN
                --RAISE NOTICE 'Iniciativa completada';
                UPDATE plan.initiatives_oaes SET completed_implement=true WHERE id=_activity.initiative_oae_id;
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
