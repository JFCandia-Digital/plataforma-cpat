"""empty message

Revision ID: e6b178e2c026
Revises: 4dc6fea67316
Create Date: 2025-09-05 12:00:53.443248

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'e6b178e2c026'
down_revision = '4dc6fea67316'
branch_labels = None
depends_on = None


def upgrade():
    # 1) Sincronizar secuencia del bigserial de public.menu.id
    op.execute("""
    SELECT setval(
        pg_get_serial_sequence('public.menu', 'id'),
        COALESCE((SELECT MAX(id) FROM public.menu), 0)
    );
    """)

    op.execute("""
    INSERT INTO public.menu
    (route, resource_id, roles, active, created_at, update_at, deleted_at)
    VALUES
    ('backoffice-resultados-definicion',
     '3fa93a13-0dc3-41e0-a66d-ad83601bd978'::uuid,
     '{"rol": ["admin_institucional", "usuario_institucional", "invitado_general", "invitado_ministerial", "invitado_institucional"]}'::jsonb,
     TRUE,
     '2024-05-29 14:45:46.000',
     '2024-05-29 14:45:46.000',
     NULL);

    INSERT INTO public.menu
    (route, resource_id, roles, active, created_at, update_at, deleted_at)
    VALUES
    ('backoffice-resultados-aprobacion',
     '3fa93a13-0dc3-41e0-a66d-ad83601bd978'::uuid,
     '{"rol": ["admin_institucional", "usuario_institucional", "invitado_general", "invitado_ministerial", "invitado_institucional"]}'::jsonb,
     TRUE,
     '2024-05-29 14:45:46.000',
     '2024-05-29 14:45:46.000',
     NULL);

    INSERT INTO public.menu
    (route, resource_id, roles, active, created_at, update_at, deleted_at)
    VALUES
    ('backoffice-resultados-validacion',
     '3fa93a13-0dc3-41e0-a66d-ad83601bd978'::uuid,
     '{"rol": ["admin_institucional", "usuario_institucional", "invitado_general", "invitado_ministerial", "invitado_institucional"]}'::jsonb,
     TRUE,
     '2024-05-29 14:45:46.000',
     '2024-05-29 14:45:46.000',
     NULL);
    """)


def downgrade():
    op.execute("""
    DELETE FROM public.menu
    WHERE route IN (
        'backoffice-resultados-definicion',
        'backoffice-resultados-aprobacion',
        'backoffice-resultados-validacion'
    );
    """)