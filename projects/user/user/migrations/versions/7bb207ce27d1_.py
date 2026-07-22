"""empty message

Revision ID: 7bb207ce27d1
Revises: 2c168d5a4f0b
Create Date: 2025-06-18 10:52:03.492381

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '7bb207ce27d1'
down_revision = '2c168d5a4f0b'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        INSERT INTO public.menu
        (id, route, resource_id, roles, active, created_at, update_at, deleted_at)
        VALUES
        (33, 'admin-gestion-notificaciones', '01257d6f-c935-45c7-a496-fda757ac9e50'::uuid, '{"rol": ["admin_agenda", "super_admin"]}'::jsonb, true, '2024-05-29 14:45:46.000', '2024-05-29 14:45:46.000', NULL),
        (34, 'admin-avances-progreso-id', '3ab8b720-42f4-4c90-9ed8-ba15a774f9a0'::uuid, '{"rol": ["admin_agenda", "super_admin"]}'::jsonb, true, '2024-05-29 14:45:46.000', '2024-05-29 14:45:46.000', NULL);
    """)

    op.execute("""
        UPDATE public."role"
        SET "displayName" = 'Responsable Institucional'
        WHERE id = 'b81f34b4-f4ad-45a7-95ed-3a8c67dac786'::uuid;
    """)


def downgrade():
    pass
