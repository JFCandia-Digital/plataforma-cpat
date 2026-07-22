"""empty message

Revision ID: 3b728cdfe21e
Revises: a094fc7b1b31
Create Date: 2025-02-05 09:46:04.333739

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '3b728cdfe21e'
down_revision = 'a094fc7b1b31'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""CREATE OR REPLACE FUNCTION public.f_current_user(_user_id varchar) 
        RETURNS JSON
        LANGUAGE plpgsql
        AS $function$
            declare
                _inssql varchar := '';
                _user JSON;
                -- Parametros
                --   1 = user_id
                /* Ejemplo de como invocar la función */
                -- select * from f_current_user('d50094ef-7b7a-4b8c-a1ff-64837f1e6bbb')
        begin
            SET datestyle='ISO, DMY';
            select row_to_json(tb1) as data from 
            (
                select 
                    usr.id, usr.rut_numero, usr.rut_dv, usr.email, usr.nombres, usr.apellido_paterno, usr.apellido_materno, 
                    usr.active, usr.created_at, usr.update_at, usr.deleted_at, usr.cargo, '[]' as roles,
                    (
                    select json_agg(tb2) from (select
                        o.id, o.codigo, o.grupo_institucion, o.codigo_oae, o.descripcion, o.fecha_cambio, 
                        o.fecha_fin, o.fecha_inicio, o.id_codificacion, o.info_extra, o.padre, 
                        o.id_codigo_padre_jerarquico, o.secuencia, o.identificador, o.vigente, 
                        o.active, o.created_at, o.update_at, o.deleted_at, 
                        (
                            select json_agg(tb3) from (
                                SELECT 
                                    r.id, r."displayName", r."name", r.active, r.created_at, uor.role_id,
                                    r.update_at, r.deleted_at, 
                                    (
                                        select json_agg(tb4) from (
                                            select p.* from "permission" p 
                                            join roles_permissions rp on rp.permission_id  = p.id
                                            where rp.role_id = uor.role_id
                                        ) tb4
                                    )  as permissions
                                FROM public.role r
                                join public.users_oaes_roles uor on uor.role_id = r.id 
                                where uor.oae_id = o.id
                            ) tb3
                        ) as role
                    from public.oae o join public.users_oaes_roles uor on uor.oae_id = o.id
                    where uor.user_id = usr.id group by 
                        o.id, o.codigo, o.grupo_institucion, o.codigo_oae, o.descripcion, o.fecha_cambio, 
                        o.fecha_fin, o.fecha_inicio, o.id_codificacion, o.padre, 
                        o.id_codigo_padre_jerarquico, o.secuencia, o.identificador, o.vigente, 
                        o.active, o.created_at, o.update_at, o.deleted_at) tb2
                    ) as oae
                from public.users usr where usr.id::text = _user_id
            )tb1 into _user;
    
            return _user;
            exception
                when others then
                    _inssql = 'Error grave f_current_user: ' || SQLERRM || ';';
                    raise notice '%', _inssql::text;
                    return '{"code": 500, "error": "Internal Server Error" }'::json;
            end;
            $function$;""")

def downgrade():
    op.execute("DROP FUNCTION public.f_current_user(_user_id varchar);")
