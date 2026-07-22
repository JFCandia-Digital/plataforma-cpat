"""empty message

Revision ID: 9a995ef81010
Revises: d634041d61b3
Create Date: 2025-05-30 10:16:32.836695

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '9a995ef81010'
down_revision = 'd634041d61b3'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    CREATE OR REPLACE FUNCTION public.f_get_role_permission(_role_id character varying)
     RETURNS json
     LANGUAGE plpgsql
    AS $function$
        DECLARE
            _menu JSON;
            _oae JSON;
            _rol RECORD;
            _permission_id RECORD;
            _count integer;    
            _inssql varchar := '';
            cursor1 refcursor;
        -- superadmin
        -- select * from public.f_get_role_permission(_role_id := '29bcfbd0-bb4f-4641-aadf-4830b335f97d')
        -- Administrador Institucional
        -- select * from public.f_get_role_permission(_role_id := 'b81f34b4-f4ad-45a7-95ed-3a8c67dac786')
        -- Administrador de Agenda
        -- select * from public.f_get_role_permission(_role_id := '5f496f13-7c8b-4881-b784-c7c12727964c')
        -- Usuario Institucional
        -- select * from public.f_get_role_permission(_role_id := '3b471d26-1eb1-417f-98ad-f2351fe906ce')
        BEGIN
            SET datestyle='ISO, DMY';

            select count(1) from role where id::text = _role_id into _count;
            if _count > 0 then

                select json_agg(tb3) from (
                    select m.route, m.roles, m.resource_id, r.name as resource,
                    ARRAY(
                        SELECT split_part(p."action",'-',2) FROM "permission" p where p.resource_id = r.id and p.id in 
                        (select permission_id from public.roles_permissions where role_id::text = _role_id)
                    ) as actions
                    from menu m
                    join resource r on m.resource_id = r.id            
                ) tb3 into _menu;

                return _menu;
            else
                return '[]';
            end if;

        EXCEPTION
            WHEN OTHERS THEN
                _inssql := 'Error grave f_get_role_permission: ' || SQLERRM || ';';
                RAISE NOTICE '%', _inssql::text;
                return '{"code": 500, "error": "Internal Server Error" }'::json;
        END;
    $function$;
    """)


def downgrade():
    op.execute("""
    DROP FUNCTION IF EXISTS public.f_get_role_permission(character varying);
    """)
