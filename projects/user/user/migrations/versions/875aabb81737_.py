"""empty message

Revision ID: 875aabb81737
Revises: 722ec2be9e40
Create Date: 2026-05-13 09:32:00.760924

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '875aabb81737'
down_revision = '722ec2be9e40'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" INSERT INTO public.resource (id, "name", active, created_at, update_at, deleted_at)
    VALUES('39641d80-08aa-4c35-a000-bbc8dc6f62e1'::uuid, 'implement', true, '2026-05-13 12:44:56.085', '2026-05-13 12:44:56.085', NULL); """)

    op.execute(""" INSERT INTO public.resource
    (id, "name", active, created_at, update_at, deleted_at)
    VALUES('e8d7d7e7-e574-4eb0-a00a-e63421de8010'::uuid, 'otfs', true, '2026-05-13 12:44:56.085', '2026-05-13 12:44:56.085', NULL); """)

    op.execute(""" INSERT INTO public.menu
    (id, route, resource_id, roles, active, created_at, update_at, deleted_at)
    VALUES(44, 'backoffice-implementar', '39641d80-08aa-4c35-a000-bbc8dc6f62e1'::uuid, '{"rol": ["admin_institucional","usuario_institucional","invitado_ministerial","invitado_general","admin_agenda","super_admin"]}'::jsonb, true, '2026-05-12 14:45:46.000', '2026-05-12 14:45:46.000', NULL); """)

    op.execute(""" INSERT INTO public.menu
    (id, route, resource_id, roles, active, created_at, update_at, deleted_at)
    VALUES(45, 'backoffice-implementar-declarar-hitos', '39641d80-08aa-4c35-a000-bbc8dc6f62e1'::uuid, '{"rol": ["admin_institucional","usuario_institucional","invitado_ministerial","invitado_general","admin_agenda","super_admin"]}'::jsonb, true, '2026-05-12 14:45:46.000', '2026-05-12 14:45:46.000', NULL); """)

    op.execute(""" INSERT INTO public.menu
    (id, route, resource_id, roles, active, created_at, update_at, deleted_at)
    VALUES(46, 'backoffice-implementar-declarar-resumen', '39641d80-08aa-4c35-a000-bbc8dc6f62e1'::uuid, '{"rol": ["admin_institucional","usuario_institucional","invitado_ministerial","invitado_general","admin_agenda","super_admin"]}'::jsonb, true, '2026-05-12 14:45:46.000', '2026-05-12 14:45:46.000', NULL); """)

    op.execute(""" INSERT INTO public.menu
    (id, route, resource_id, roles, active, created_at, update_at, deleted_at)
    VALUES(47, 'backoffice-implementar-formulario-id', '39641d80-08aa-4c35-a000-bbc8dc6f62e1'::uuid, '{"rol": ["admin_institucional","usuario_institucional","invitado_ministerial","invitado_general","admin_agenda","super_admin"]}'::jsonb, true, '2026-05-12 14:45:46.000', '2026-05-12 14:45:46.000', NULL); """)

    op.execute(""" INSERT INTO public.menu
    (id, route, resource_id, roles, active, created_at, update_at, deleted_at)
    VALUES(48, 'backoffice-implementar-formulario-oae-oae_id-id', '39641d80-08aa-4c35-a000-bbc8dc6f62e1'::uuid, '{"rol": ["admin_institucional","usuario_institucional","invitado_ministerial","invitado_general","admin_agenda","super_admin"]}'::jsonb, true, '2026-05-12 14:45:46.000', '2026-05-12 14:45:46.000', NULL); """)

    op.execute(""" INSERT INTO public.menu
    (id, route, resource_id, roles, active, created_at, update_at, deleted_at)
    VALUES(49, 'admin-gestion-otf', 'e8d7d7e7-e574-4eb0-a00a-e63421de8010'::uuid, '{"rol": ["admin_institucional","usuario_institucional","invitado_ministerial","invitado_general","admin_agenda","super_admin"]}'::jsonb, true, '2026-05-12 14:45:46.000', '2026-05-12 14:45:46.000', NULL); """)


def downgrade():
    op.execute(""" DELETE FROM public.menu WHERE id IN (44, 45, 46, 47, 48, 49);""")
    op.execute("""
        DELETE FROM public.resource 
        WHERE id IN (
            '39641d80-08aa-4c35-a000-bbc8dc6f62e1', 
            'e8d7d7e7-e574-4eb0-a00a-e63421de8010'
        );
    """)