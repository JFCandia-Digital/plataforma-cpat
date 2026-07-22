"""empty message

Revision ID: 1c370d32beb4
Revises: e6b178e2c026
Create Date: 2025-09-22 18:02:10.359700

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '1c370d32beb4'
down_revision = 'e6b178e2c026'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        INSERT INTO public.menu
        (id, route, resource_id, roles, active, created_at, update_at, deleted_at)
        VALUES(
            40,
            'backoffice-resultados-diagnostico',
            '3fa93a13-0dc3-41e0-a66d-ad83601bd978'::uuid,
            '{"rol": ["admin_institucional", "usuario_institucional", "invitado_general", "invitado_ministerial", "invitado_institucional", "super_admin"]}'::jsonb,
            true,
            '2024-05-29 14:45:46.000',
            '2024-05-29 14:45:46.000',
            NULL
        );
    """)


def downgrade():
    op.execute("""
        DELETE FROM public.menu
        WHERE id = 40
          AND route = 'backoffice-resultados-diagnostico';
    """)
