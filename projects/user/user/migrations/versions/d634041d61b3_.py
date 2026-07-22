"""empty message

Revision ID: d634041d61b3
Revises: 0470de0ee2eb
Create Date: 2025-05-30 09:08:23.673658

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = 'd634041d61b3'
down_revision = '0470de0ee2eb'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
    DROP FUNCTION IF EXISTS public.f_get_role_permission(varchar);
    
    CREATE OR REPLACE FUNCTION public.f_get_users(
        _user_id character varying DEFAULT NULL::character varying, 
        _oae_id character varying DEFAULT NULL::character varying, 
        _rol_name character varying DEFAULT NULL::character varying
    )
    RETURNS SETOF t_user
    LANGUAGE plpgsql
    AS $function$
    DECLARE
        varReturn public.t_user;
        _users RECORD;
        _oae JSON;
        _rol JSON;
        _count_oae integer;    
        _inssql varchar := '';
        cursor1 refcursor;

    -- select * from public.f_get_users(_oae_id := '78df4e68-8d78-4608-8183-a9a7c58eefd8', _rol_name := 'super_admin')
    -- select * from public.f_get_users(_oae_id := '78df4e68-8d78-4608-8183-a9a7c58eefd8', _rol_name := 'admin_agenda')
    -- select * from public.f_get_users(_oae_id := '78df4e68-8d78-4608-8183-a9a7c58eefd8', _rol_name := 'admin_institucional')
    BEGIN
        SET datestyle='ISO, DMY';

        --_inssql := 'SELECT * FROM public.users WHERE deleted_at IS NULL';
        _inssql := 'SELECT 
            u.id, u.rut_numero, u.rut_dv, u.email, u.nombres, u.apellido_paterno, u.apellido_materno, u.active, u.created_at, u.update_at, u.deleted_at, u.cargo 
            FROM public.users u
            join public.users_oaes_roles uor on u.id = uor.user_id
            WHERE u.deleted_at IS NULL';

        IF _rol_name NOT IN ('super_admin','admin_agenda') THEN
            -- Agregar filtro por oae_id 
            IF _oae_id IS NOT NULL THEN
                _inssql := _inssql || ' AND uor.oae_id = ''' || _oae_id || '''';  
            END IF;
            _inssql := _inssql || ' AND uor.role_id not in (''29bcfbd0-bb4f-4641-aadf-4830b335f97d'',''5f496f13-7c8b-4881-b784-c7c12727964c'')';
        END IF;

        -- Agregar filtro por user_id 
        IF _user_id IS NOT NULL THEN
            _inssql := _inssql || ' AND u.id = ''' || _user_id || '''';
        END IF;

        _inssql := _inssql || ' GROUP BY u.id, u.rut_numero, u.rut_dv, u.email, u.nombres, u.apellido_paterno, u.apellido_materno, u.active, u.created_at, u.update_at, u.deleted_at, u.cargo ORDER BY u.nombres ASC';

        --RAISE NOTICE 'SQL %', _inssql;

        OPEN cursor1 FOR EXECUTE _inssql;
        FETCH cursor1 INTO _users;
        WHILE FOUND LOOP
            varReturn := NULL;
            varReturn.roles := '[]';
            varReturn.oae := '[]'; 

            -- Obtener OAE asociado al usuario
            SELECT count(1) FROM public.users_oaes_roles WHERE user_id = _users.id INTO _count_oae;
            IF (_count_oae > 0) THEN
                SELECT json_agg(tb2) FROM 
                    (SELECT
                        o.id, o.codigo, o.grupo_institucion, o.codigo_oae, o.descripcion,
                        TO_CHAR(o.fecha_cambio::timestamp, 'YYYY-MM-DD HH24:MI:SS') AS fecha_cambio,
                        TO_CHAR(o.fecha_fin::timestamp, 'YYYY-MM-DD HH24:MI:SS') AS fecha_fin,
                        TO_CHAR(o.fecha_inicio::timestamp, 'YYYY-MM-DD HH24:MI:SS') AS fecha_inicio, 
                        o.id_codificacion, o.info_extra, o.padre, o.id_codigo_padre_jerarquico, 
                        o.secuencia, o.identificador, o.vigente, o.active, 
                        TO_CHAR(o.created_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') AS created_at,
                        TO_CHAR(o.update_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') AS update_at,
                        TO_CHAR(o.deleted_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') AS deleted_at,
                        (
                            SELECT json_agg(tb3) FROM (
                                SELECT 
                                    r.id, r."displayName", r."name", r.active, uor.role_id,
                                    r.update_at, r.deleted_at,
                                    TO_CHAR(r.created_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') AS created_at,
                                    TO_CHAR(r.update_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') AS update_at,
                                    TO_CHAR(r.deleted_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') AS deleted_at,
                                    (
                                        select json_agg(tb4) from (
                                            select m.route, m.roles, m.resource_id, r.name as resource,
                                            ARRAY(
                                                SELECT split_part(p."action",'-',2) FROM "permission" p where p.resource_id = r.id and p.id in 
                                                (select permission_id from public.roles_permissions where role_id = uor.role_id)
                                            ) as actions
                                            from menu m
                                            join resource r on m.resource_id = r.id            
                                        ) tb4
                                    ) AS permissions
                                /* (
                                        SELECT json_agg(tb4) FROM (
                                            SELECT p.id, p."action", p.resource_id, p.active, 
                                            TO_CHAR(p.created_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') AS created_at,
                                            TO_CHAR(p.update_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') AS update_at,
                                            TO_CHAR(p.deleted_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') AS deleted_at
                                            FROM public."permission" p
                                            JOIN public.roles_permissions rp ON rp.permission_id = p.id
                                            WHERE rp.role_id = uor.role_id
                                        ) tb4
                                    ) AS permissions */
                                FROM public.role r
                                JOIN public.users_oaes_roles uor ON uor.role_id = r.id 
                                WHERE uor.oae_id = o.id AND uor.user_id = _users.id
                            ) tb3
                        ) AS role
                    FROM public.oae o 
                    JOIN public.users_oaes_roles uor ON uor.oae_id = o.id
                    WHERE uor.user_id = _users.id 
                    GROUP BY o.id, o.codigo, o.grupo_institucion, o.codigo_oae, o.descripcion, 
                            o.id_codificacion, o.padre, o.id_codigo_padre_jerarquico, o.secuencia, 
                            o.identificador, o.vigente, o.active, o.fecha_cambio, o.fecha_fin, 
                            o.fecha_inicio, o.created_at, o.update_at, o.deleted_at
                ) tb2
                INTO _oae;

                varReturn.oae := _oae;
            END IF;

            varReturn.id := _users.id;
            varReturn.rut_numero := _users.rut_numero; 
            varReturn.rut_dv := _users.rut_dv; 
            varReturn.email := _users.email; 
            varReturn.nombres := _users.nombres;
            varReturn.cargo := _users.cargo;
            varReturn.apellido_paterno := _users.apellido_paterno; 
            varReturn.apellido_materno := _users.apellido_materno; 
            varReturn.active := _users.active; 

            RETURN NEXT varReturn; 
            FETCH cursor1 INTO _users;
        END LOOP;

        CLOSE cursor1;

    EXCEPTION
        WHEN OTHERS THEN
            _inssql := 'Error grave f_get_users: ' || SQLERRM || ';';
            RAISE NOTICE '%', _inssql::text;
            RETURN NEXT varReturn;
    END;
    $function$;
    """)


def downgrade():
    op.execute("""
    DROP FUNCTION IF EXISTS public.f_get_users(
        _user_id character varying,
        _oae_id character varying,
        _rol_name character varying
    );
    """)
