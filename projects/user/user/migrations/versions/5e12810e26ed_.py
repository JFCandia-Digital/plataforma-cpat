"""empty message

Revision ID: 5e12810e26ed
Revises: 9931a73d0003
Create Date: 2025-03-28 12:29:52.961212

"""
from alembic import op

# revision identifiers, used by Alembic.
revision = '5e12810e26ed'
down_revision = '9931a73d0003'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""DROP FUNCTION public.f_get_users(varchar);""")
    op.execute("""DROP TYPE public.t_user;""")

    op.execute("""CREATE TYPE public.t_user AS (  
        id uuid,
        rut_numero int4,
        rut_dv varchar(5),
        email varchar(50),
        nombres varchar(50),
        apellido_paterno varchar(50),
        apellido_materno varchar(50),
        cargo varchar(100),
        active bool,
        roles json,
        oae json );""")

    op.execute("""
        CREATE OR REPLACE FUNCTION public.f_get_users(
            _user_id character varying DEFAULT NULL,
            _oae_id character varying DEFAULT NULL
        )
        RETURNS SETOF public.t_user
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
        BEGIN
            SET datestyle='ISO, DMY';
    
            _inssql := 'SELECT * FROM public.users WHERE deleted_at IS NULL';
    
            -- Agregar filtro por user_id 
            IF _user_id IS NOT NULL THEN
                _inssql := _inssql || ' AND id = ''' || _user_id || '''';
            END IF;
    
            -- Agregar filtro por oae_id 
            IF _oae_id IS NOT NULL THEN
                _inssql := _inssql || ' AND id IN (SELECT user_id FROM public.users_oaes_roles WHERE users_oaes_roles.oae_id = ''' || _oae_id || ''')';    
            END IF;
    
            _inssql := _inssql || ' ORDER BY nombres ASC';
    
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
    op.execute("DROP FUNCTION IF EXISTS public.f_get_users(varchar, varchar);")
    op.execute("DROP TYPE public.t_user;")

