"""empty message

Revision ID: 517f5f30cdbe
Revises: bd4af958a010
Create Date: 2026-03-10 12:45:48.479170

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '517f5f30cdbe'
down_revision = 'bd4af958a010'
branch_labels = None
depends_on = None


from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

def upgrade():
    op.add_column('activities_milestones', 
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True), 
        schema='plan'
    )
    op.add_column('activities_milestones', 
        sa.Column('status', sa.String(), nullable=True), 
        schema='plan'
    )
    op.add_column('activities_milestones', 
        sa.Column('not_applicable', sa.Boolean(), nullable=True), 
        schema='plan'
    )
    op.add_column('activities_milestones', 
        sa.Column('response', postgresql.JSONB(astext_type=sa.Text()), nullable=True), 
        schema='plan'
    )


def downgrade():
    op.drop_column('activities_milestones', 'response', schema='plan')
    op.drop_column('activities_milestones', 'not_applicable', schema='plan')
    op.drop_column('activities_milestones', 'status', schema='plan')
    op.drop_column('activities_milestones', 'updated_by', schema='plan')