"""empty message

Revision ID: 858228ef09d7
Revises: 9fc2cdef3381
Create Date: 2025-07-08 16:58:20.215539

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '858228ef09d7'
down_revision = '9fc2cdef3381'
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()
    updates = [28, 29, 31, 32, 30]
    roles_jsonb = '{"rol": ["admin_institucional", "usuario_institucional", "invitado_general", "invitado_ministerial", "usuario_institucional"]}'

    for menu_id in updates:
        conn.execute(
            sa.text("""
                UPDATE public.menu 
                SET roles = CAST(:roles AS JSONB)
                WHERE id = :id
            """),
            {"roles": roles_jsonb, "id": menu_id}
        )

def downgrade():
    pass
