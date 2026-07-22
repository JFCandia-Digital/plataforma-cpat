"""empty message

Revision ID: 12a66f96bcdd
Revises: 836e5650244f
Create Date: 2025-05-29 12:56:42.984799

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '12a66f96bcdd'
down_revision = '836e5650244f'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'menu',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('route', sa.Text(), nullable=False),
        sa.Column('resource_id', postgresql.UUID(), nullable=True),
        sa.Column('roles', postgresql.JSONB(), nullable=True),
        sa.Column('active', sa.Boolean(), nullable=True, server_default=sa.text('false')),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('update_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['resource_id'], ['resource.id'], name='menu_resource_id_fkey')
    )

def downgrade():
    op.drop_table('menu')
