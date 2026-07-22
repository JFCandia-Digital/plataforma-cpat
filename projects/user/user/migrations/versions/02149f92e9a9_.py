"""empty message

Revision ID: 02149f92e9a9
Revises: ef107a7fc2e3
Create Date: 2025-12-17 11:44:14.266531

"""
from alembic import op
from sqlalchemy import text


# revision identifiers, used by Alembic.
revision = '02149f92e9a9'
down_revision = 'ef107a7fc2e3'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(text("""
        INSERT INTO public.menu (id, route, resource_id, roles, active, created_at, update_at)
        VALUES (41, 'admin-declarar', '8654e573-ed0e-4f49-bca7-0417ef3db173', 
                '{"rol": ["admin_agenda", "super_admin"]}', true, '2024-05-29 14:45:46', '2024-05-29 14:45:46')
                    """))

    op.execute(text("""
                    INSERT INTO public.menu (id, route, resource_id, roles, active, created_at, update_at)
                    VALUES (42, 'admin-declarar-oae-oae_id-id', '8654e573-ed0e-4f49-bca7-0417ef3db173',
                            '{"rol": ["super_admin", "admin_agenda"]}', true, '2024-05-29 14:45:46',
                            '2024-05-29 14:45:46')
                    """))


def downgrade():
    op.execute(text("DELETE FROM public.menu WHERE id = 41"))
    op.execute(text("DELETE FROM public.menu WHERE id = 42"))
