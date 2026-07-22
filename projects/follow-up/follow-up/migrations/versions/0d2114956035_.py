"""empty message

Revision ID: 0d2114956035
Revises: ded582eecde1
Create Date: 2026-03-10 15:18:51.811744

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0d2114956035'
down_revision = 'ded582eecde1'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        ALTER TABLE plan.activities_milestones 
        ALTER COLUMN status TYPE BOOLEAN 
        USING status::boolean
    """)
    
    op.execute('ALTER TABLE plan.activities_milestones ALTER COLUMN status SET DEFAULT NULL')

def downgrade():
    op.execute("""
        ALTER TABLE plan.activities_milestones 
        ALTER COLUMN status TYPE VARCHAR 
        USING status::text
    """)