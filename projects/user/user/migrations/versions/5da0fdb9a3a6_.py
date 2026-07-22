"""empty message

Revision ID: 5da0fdb9a3a6
Revises: eba2d7c55c84
Create Date: 2025-02-12 11:34:31.401855

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '5da0fdb9a3a6'
down_revision = 'eba2d7c55c84'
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

    op.execute("""CREATE OR REPLACE FUNCTION public.f_get_users(_user_id character varying)
        RETURNS SETOF t_user
        LANGUAGE plpgsql
        AS $function$
        declare
            varReturn public.t_user;
            _users RECORD;
            _oae JSON;
            _rol JSON;
            _count_oae integer;	
            _inssql varchar := '';
            _oaesql varchar := '';
            cursor1 refcursor;
            cursor2 refcursor;
    
            -- Parametros
            --   1 = Año a consultar
            /* Ejemplo de como invocar la función */
            -- select * from public.f_get_users('0');
            -- select * from public.f_get_users('fdd60a24-a80c-405f-b5ba-ff3450810b9c');
    
            -- DROP TYPE public.t_user;
            /*
            CREATE TYPE public.t_user AS (  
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
                oae json
            );
            */
    
            begin
                SET datestyle='ISO, DMY';
                _inssql = 'select * from public.users where deleted_at is null';
    
                IF (length(_user_id) > 2) THEN
                    _inssql = _inssql || ' and id = ''' || _user_id || '''';
                END IF;
    
                _inssql = _inssql || ' order by nombres asc';
    
                open cursor1 for execute _inssql;
                fetch cursor1 into _users;
                while found loop
                    varReturn := null;
                    varReturn.roles := '[]';
                    varReturn.oae := '[]'; 
    
                    select count(1) from public.users_oaes_roles where user_id = _users.id into _count_oae;
                    IF (_count_oae > 0) THEN
    
                        select json_agg(tb2) from 
                            (select
                                o.id, o.codigo, o.grupo_institucion, o.codigo_oae, o.descripcion,
                                TO_CHAR(o.fecha_cambio::timestamp, 'YYYY-MM-DD HH24:MI:SS') as fecha_cambio,
                                TO_CHAR(o.fecha_fin::timestamp, 'YYYY-MM-DD HH24:MI:SS') as fecha_fin,
                                TO_CHAR(o.fecha_inicio::timestamp, 'YYYY-MM-DD HH24:MI:SS') as fecha_inicio, 
                                o.id_codificacion, o.info_extra, o.padre, o.id_codigo_padre_jerarquico, 
                                o.secuencia, o.identificador, o.vigente, o.active, 
                                TO_CHAR(o.created_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') as created_at,
                                TO_CHAR(o.update_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') as update_at,
                                TO_CHAR(o.deleted_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') as deleted_at,
                                (
                                    select json_agg(tb3) from (
                                        SELECT 
                                            r.id, r."displayName", r."name", r.active, uor.role_id,
                                            r.update_at, r.deleted_at,
                                            TO_CHAR(r.created_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') as created_at,
                                            TO_CHAR(r.update_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') as update_at,
                                            TO_CHAR(r.deleted_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') as deleted_at,
                                            (
                                                select json_agg(tb4) from (
    
                                                    SELECT p.id, p."action", p.resource_id, p.active, 
                                                    TO_CHAR(p.created_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') as created_at,
                                                    TO_CHAR(p.update_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') as update_at,
                                                    TO_CHAR(p.deleted_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') as deleted_at
                                                    FROM public."permission" p
                                                    join public.roles_permissions rp on rp.permission_id  = p.id
                                                    where rp.role_id = uor.role_id
                                                ) tb4
                                            )  as permissions
                                        FROM public.role r
                                        join public.users_oaes_roles uor on uor.role_id = r.id 
                                        where uor.oae_id = o.id and uor.user_id = _users.id
                                    ) tb3
                                ) as role
                            from public.oae o join public.users_oaes_roles uor on uor.oae_id = o.id
                            where uor.user_id = _users.id group by 
                                o.id, o.codigo, o.grupo_institucion, o.codigo_oae, o.descripcion, 
                                o.id_codificacion, o.padre, o.id_codigo_padre_jerarquico, o.secuencia, 
                                o.identificador, o.vigente, o.active, o.fecha_cambio, o.fecha_fin, 
                                o.fecha_inicio, o.created_at, o.update_at, o.deleted_at
                        ) tb2
                        into _oae;
    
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
    
                    return next varReturn; 
                fetch cursor1 into _users;
                end loop;
                close cursor1;
    
        exception
            when others then
            _inssql = 'Error grave f_get_users: ' || SQLERRM || ';';
            raise notice '%', _inssql::text;
    
                return next varReturn;
            end;
        $function$;""")


def downgrade():
    op.execute("DROP FUNCTION public.f_get_users(_user_id character varying);")
    op.execute("DROP TYPE public.t_user;")

    op.execute("""CREATE TYPE public.t_user AS (  
                        id uuid,
                        rut_numero int4,
                        rut_dv varchar(5),
                        email varchar(50),
                        nombres varchar(50),
                        apellido_paterno varchar(50),
                        apellido_materno varchar(50),
                        active bool,
                        roles json,
                        oae json
                    );""")

    op.execute("""CREATE OR REPLACE FUNCTION public.f_get_users(_user_id character varying)
                    RETURNS SETOF t_user
                    LANGUAGE plpgsql
                    AS $function$
                    declare
                        varReturn public.t_user;
                        _users RECORD;
                        _oae JSON;
                        _rol JSON;
                        _count_oae integer;	
                        _inssql varchar := '';
                        _oaesql varchar := '';
                        cursor1 refcursor;
                        cursor2 refcursor;

                        -- Parametros
                        --   1 = Año a consultar
                        /* Ejemplo de como invocar la función */
                        -- select * from public.f_get_users('0');
                        -- select * from public.f_get_users('fdd60a24-a80c-405f-b5ba-ff3450810b9c');

                        -- DROP TYPE public.t_user;
                        /*
                        CREATE TYPE public.t_user AS (  
                            id uuid,
                            rut_numero int4,
                            rut_dv varchar(5),
                            email varchar(50),
                            nombres varchar(50),
                            apellido_paterno varchar(50),
                            apellido_materno varchar(50),
                            active bool,
                            roles json,
                            oae json
                        );
                        */

                        begin
                            SET datestyle='ISO, DMY';
                            _inssql = 'select * from public.users where deleted_at is null';

                            IF (length(_user_id) > 2) THEN
                                _inssql = _inssql || ' and id = ''' || _user_id || '''';
                            END IF;

                            _inssql = _inssql || ' order by nombres asc';

                            open cursor1 for execute _inssql;
                            fetch cursor1 into _users;
                            while found loop
                                varReturn := null;
                                varReturn.roles := '[]';
                                varReturn.oae := '[]'; 

                                select count(1) from public.users_oaes_roles where user_id = _users.id into _count_oae;
                                IF (_count_oae > 0) THEN

                                    select json_agg(tb2) from 
                                        (select
                                            o.id, o.codigo, o.grupo_institucion, o.codigo_oae, o.descripcion,
                                            TO_CHAR(o.fecha_cambio::timestamp, 'YYYY-MM-DD HH24:MI:SS') as fecha_cambio,
                                            TO_CHAR(o.fecha_fin::timestamp, 'YYYY-MM-DD HH24:MI:SS') as fecha_fin,
                                            TO_CHAR(o.fecha_inicio::timestamp, 'YYYY-MM-DD HH24:MI:SS') as fecha_inicio, 
                                            o.id_codificacion, o.info_extra, o.padre, o.id_codigo_padre_jerarquico, 
                                            o.secuencia, o.identificador, o.vigente, o.active, 
                                            TO_CHAR(o.created_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') as created_at,
                                            TO_CHAR(o.update_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') as update_at,
                                            TO_CHAR(o.deleted_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') as deleted_at,
                                            (
                                                select json_agg(tb3) from (
                                                    SELECT 
                                                        r.id, r."displayName", r."name", r.active, uor.role_id,
                                                        r.update_at, r.deleted_at,
                                                        TO_CHAR(r.created_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') as created_at,
                                                        TO_CHAR(r.update_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') as update_at,
                                                        TO_CHAR(r.deleted_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') as deleted_at,
                                                        (
                                                            select json_agg(tb4) from (

                                                                SELECT p.id, p."action", p.resource_id, p.active, 
                                                                TO_CHAR(p.created_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') as created_at,
                                                                TO_CHAR(p.update_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') as update_at,
                                                                TO_CHAR(p.deleted_at::timestamp, 'YYYY-MM-DD HH24:MI:SS') as deleted_at
                                                                FROM public."permission" p
                                                                join public.roles_permissions rp on rp.permission_id  = p.id
                                                                where rp.role_id = uor.role_id
                                                            ) tb4
                                                        )  as permissions
                                                    FROM public.role r
                                                    join public.users_oaes_roles uor on uor.role_id = r.id 
                                                    where uor.oae_id = o.id and uor.user_id = _users.id
                                                ) tb3
                                            ) as role
                                        from public.oae o join public.users_oaes_roles uor on uor.oae_id = o.id
                                        where uor.user_id = _users.id group by 
                                            o.id, o.codigo, o.grupo_institucion, o.codigo_oae, o.descripcion, 
                                            o.id_codificacion, o.padre, o.id_codigo_padre_jerarquico, o.secuencia, 
                                            o.identificador, o.vigente, o.active, o.fecha_cambio, o.fecha_fin, 
                                            o.fecha_inicio, o.created_at, o.update_at, o.deleted_at
                                    ) tb2
                                    into _oae;

                                    varReturn.oae := _oae;
                                END IF;

                                varReturn.id := _users.id;
                                varReturn.rut_numero := _users.rut_numero; 
                                varReturn.rut_dv := _users.rut_dv; 
                                varReturn.email := _users.email; 
                                varReturn.nombres := _users.nombres;
                                varReturn.apellido_paterno := _users.apellido_paterno; 
                                varReturn.apellido_materno := _users.apellido_materno; 
                                varReturn.active := _users.active; 

                                return next varReturn; 
                            fetch cursor1 into _users;
                            end loop;
                            close cursor1;

                    exception
                        when others then
                        _inssql = 'Error grave f_get_users: ' || SQLERRM || ';';
                        raise notice '%', _inssql::text;

                            return next varReturn;
                        end;
                    $function$;
                    """)
