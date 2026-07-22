"""empty message

Revision ID: d4d633874ec6
Revises: 5d07230f12b7
Create Date: 2026-03-30 12:03:31.194471

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'd4d633874ec6'
down_revision = '5d07230f12b7'
branch_labels = None
depends_on = None


def upgrade():
    op.drop_column('activities_milestones', 'updated_by', schema='plan')

    op.add_column('activities_milestones', 
        sa.Column('updated_by', postgresql.JSONB(), nullable=True), 
        schema='plan'
    )

def downgrade():
    op.drop_column('activities_milestones', 'updated_by', schema='plan')
    
    op.add_column('activities_milestones', 
        sa.Column('updated_by', postgresql.UUID(), nullable=True), 
        schema='plan'
    )