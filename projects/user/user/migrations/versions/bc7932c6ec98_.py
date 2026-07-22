"""empty message

Revision ID: bc7932c6ec98
Revises: 284e7412ddc6
Create Date: 2025-07-10 16:56:59.432748

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = 'bc7932c6ec98'
down_revision = '284e7412ddc6'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'reports_profiles',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('report_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('role_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('law_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('active', sa.Boolean, nullable=True, server_default=sa.text('false')),
        sa.Column('created_at', sa.TIMESTAMP, nullable=False),
        sa.Column('update_at', sa.TIMESTAMP, nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name='reports_profiles_pkey'),
        sa.UniqueConstraint('report_id', 'role_id', 'law_id', name='reports_profiles_unique')
    )

def downgrade():
    op.drop_table('reports_profiles')