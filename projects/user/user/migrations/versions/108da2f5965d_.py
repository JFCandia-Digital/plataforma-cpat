"""empty message

Revision ID: 108da2f5965d
Revises: 9587a88ede44
Create Date: 2026-06-02 15:37:21.903356

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '108da2f5965d'
down_revision = '9587a88ede44'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" 
        CREATE OR REPLACE FUNCTION public.f_get_users(_user_id character varying DEFAULT NULL::character varying, _oae_id character varying DEFAULT NULL::character varying, _rol_name character varying DEFAULT NULL::character varying)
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
            -- SELECT * FROM public.f_get_users(_user_id := 'fdd60a24-a80c-405f-b5ba-ff3450810b9c')
            BEGIN
                SET datestyle='ISO, DMY';

                _inssql := 'SELECT 
                    u.id, u.rut_numero, u.rut_dv, u.email, u.nombres, u.apellido_paterno, u.apellido_materno, u.active, u.created_at, u.update_at, u.deleted_at, u.cargo 
                    FROM public.users u
                    join public.users_oaes_roles uor on u.id = uor.user_id
                    WHERE u.deleted_at IS NULL';

                IF _rol_name NOT IN ('super_admin','admin_agenda') THEN
                    IF _oae_id IS NOT NULL THEN
                        _inssql := _inssql || ' AND uor.oae_id = ''' || _oae_id || '''';  
                    END IF;
                    _inssql := _inssql || ' AND uor.role_id not in (''29bcfbd0-bb4f-4641-aadf-4830b335f97d'',''5f496f13-7c8b-4881-b784-c7c12727964c'')';
                END IF;

                IF _user_id IS NOT NULL THEN
                    _inssql := _inssql || ' AND u.id = ''' || _user_id || '''';
                END IF;

                _inssql := _inssql || ' GROUP BY u.id, u.rut_numero, u.rut_dv, u.email, u.nombres, u.apellido_paterno, u.apellido_materno, u.active, u.created_at, u.update_at, u.deleted_at, u.cargo ORDER BY u.nombres ASC';

                OPEN cursor1 FOR EXECUTE _inssql;
                FETCH cursor1 INTO _users;
                WHILE FOUND LOOP
                    varReturn := NULL;
                    varReturn.roles := '[]';
                    varReturn.oae := '[]'; 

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
                                /*(
                                    SELECT count(1) FROM public.users_oaes_roles uor 
                                    JOIN public.role r ON uor.role_id = r.id
                                    where r.name IN ('admin_institucional', 'usuario_institucional', 'invitado_general', 'invitado_ministerial') 
                                    and uor.oae_id = o.id and uor.deleted_at is null and r.deleted_at is null
                                ) as colaboradores, */
                                (

                                    SELECT json_agg(tb3) FROM (
                                        SELECT 
                                            r.id, r."displayName", r."name", r.active, uor.role_id,
                                            r.update_at, r.deleted_at,
                                            TO_CHAR(r.created_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') AS created_at,
                                            TO_CHAR(r.update_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') AS update_at,
                                            TO_CHAR(r.deleted_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') AS deleted_at,
                                            (
                                                SELECT json_agg(tb4) FROM (
                                                    SELECT p.id, p."action", p.resource_id, p.active, 
                                                    TO_CHAR(p.created_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') AS created_at,
                                                    TO_CHAR(p.update_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') AS update_at,
                                                    TO_CHAR(p.deleted_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') AS deleted_at
                                                    FROM public."permission" p
                                                    JOIN public.roles_permissions rp ON rp.permission_id = p.id
                                                    WHERE rp.role_id = uor.role_id
                                                ) tb4
                                            ) AS permissions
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
    pass
