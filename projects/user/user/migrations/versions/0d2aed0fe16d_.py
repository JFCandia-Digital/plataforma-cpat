"""empty message

Revision ID: 0d2aed0fe16d
Revises: 5e5ddb8067c8
Create Date: 2025-05-29 13:04:12.656503

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '0d2aed0fe16d'
down_revision = '5e5ddb8067c8'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    CREATE OR REPLACE FUNCTION public.f_get_role_permission(_rol_name character varying)
     RETURNS json
     LANGUAGE plpgsql
    AS $function$
    DECLARE
        _menu JSON;
        _oae JSON;
        _rol RECORD;
        _permission_id RECORD;
        _count_oae integer;    
        _inssql varchar := '';
        cursor1 refcursor;

    -- select * from public.f_get_role_permission(_rol_name := 'super_admin')
    -- select * from public.f_get_role_permission(_rol_name := 'admin_agenda')
    -- select * from public.f_get_role_permission(_rol_name := 'admin_institucional')
    -- select * from public.f_get_role_permission(_rol_name := 'usuario_institucional')
    BEGIN
        SET datestyle='ISO, DMY';

        select * from role where name = _rol_name into _rol;

        --RAISE NOTICE 'rol: %', _rol;

        select json_agg(tb3) from (
            select m.route, m.roles, m.resource_id, r.name as resource,
            ARRAY(
                SELECT split_part(p."action",'-',2) FROM "permission" p where p.resource_id = r.id and p.id in 
                (select permission_id from public.roles_permissions where role_id = _rol.id)
            ) as actions
            from menu m
            join resource r on m.resource_id = r.id			
        ) tb3 into _menu;

        return _menu;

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
