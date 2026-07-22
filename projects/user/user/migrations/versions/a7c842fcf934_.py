"""empty message

Revision ID: a7c842fcf934
Revises: 04ac10834f65
Create Date: 2025-06-18 12:16:04.746705

"""
from alembic import op
from sqlalchemy.sql import text


# revision identifiers, used by Alembic.
revision = 'a7c842fcf934'
down_revision = '04ac10834f65'
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()

    law_id = "20b534d7-e398-4052-a132-c56e657b33f7"

    conn.execute(text("""
        UPDATE automatic_notifications
        SET law_id = :law_id
        WHERE label IN (
            'cierre_periodo',
            'crear_periodo',
            'eliminar_usuario',
            'crear_usuario'
        )
    """), {"law_id": law_id})


def downgrade():
    pass
