"""empty message

Revision ID: 53a196736af1
Revises: bc7932c6ec98
Create Date: 2025-07-11 08:48:30.512092

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '53a196736af1'
down_revision = 'bc7932c6ec98'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'reports',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('label', sa.String(length=80), nullable=False),
        sa.Column('name', sa.Text, nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('filters', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('extension', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('order', sa.Integer, nullable=True),
        sa.Column('active', sa.Boolean, nullable=True, server_default=sa.text('false')),
        sa.Column('created_at', sa.TIMESTAMP, nullable=False),
        sa.Column('update_at', sa.TIMESTAMP, nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name='reports_pkey')
    )

def downgrade():
    op.drop_table('reports')
