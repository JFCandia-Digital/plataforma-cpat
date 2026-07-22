"""empty message

Revision ID: 95920dfd9fe4
Revises: 90736bb3f56f
Create Date: 2026-01-26 15:36:56.277973

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '95920dfd9fe4'
down_revision = '90736bb3f56f'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
            'job_errors',
            sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("gen_random_uuid()")),
            sa.Column('period_id', postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column('error', sa.Text(), nullable=False),
            sa.Column('active', sa.Boolean(), nullable=True, server_default=sa.text("true")),
            sa.Column('created_at', sa.DateTime(), nullable=False),
            sa.Column('update_at', sa.DateTime(), nullable=False),
            sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
            sa.PrimaryKeyConstraint('id'),
            schema='history'
        )

def downgrade():
    op.drop_table('job_errors', schema='history')