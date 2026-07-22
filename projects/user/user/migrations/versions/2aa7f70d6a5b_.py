"""empty message

Revision ID: 2aa7f70d6a5b
Revises: 5e7bffb1c339
Create Date: 2025-06-26 14:28:31.943043

"""
from alembic import op
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '2aa7f70d6a5b'
down_revision = '5e7bffb1c339'
branch_labels = None
depends_on = None


def upgrade():
    # Actualizar datos existentes al UUID deseado antes de cambiar el tipo
    op.execute("""
        UPDATE automatic_notifications
        SET law_id = '20b534d7-e398-4052-a132-c56e657b33f7'
        WHERE law_id IS NOT NULL
    """)
    op.execute("""
        UPDATE notifications
        SET law_id = '20b534d7-e398-4052-a132-c56e657b33f7'
        WHERE law_id IS NOT NULL
    """)

    op.execute("""
        ALTER TABLE automatic_notifications
        ALTER COLUMN law_id TYPE UUID USING law_id::uuid
    """)
    op.execute("""
        ALTER TABLE notifications
        ALTER COLUMN law_id TYPE UUID USING law_id::uuid
    """)

    op.alter_column('automatic_notifications', 'law_id', nullable=True)
    op.alter_column('notifications', 'law_id', nullable=True)

def downgrade():
    pass
