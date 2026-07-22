"""empty message

Revision ID: 8325fcbb5102
Revises: 6c6518f04928
Create Date: 2026-03-10 13:43:01.273903

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '8325fcbb5102'
down_revision = '6c6518f04928'
branch_labels = None
depends_on = None


def upgrade():
    op.execute('ALTER TABLE plan.activities_milestones ADD COLUMN IF NOT EXISTS updated_by UUID NULL')
    op.execute('ALTER TABLE plan.activities_milestones ADD COLUMN IF NOT EXISTS status VARCHAR NULL')
    op.execute('ALTER TABLE plan.activities_milestones ADD COLUMN IF NOT EXISTS not_applicable BOOLEAN NULL')
    op.execute('ALTER TABLE plan.activities_milestones ADD COLUMN IF NOT EXISTS response JSONB NULL')

def downgrade():
    op.execute('ALTER TABLE plan.activities_milestones DROP COLUMN IF EXISTS updated_by')
    op.execute('ALTER TABLE plan.activities_milestones DROP COLUMN IF EXISTS status')
    op.execute('ALTER TABLE plan.activities_milestones DROP COLUMN IF EXISTS not_applicable')
    op.execute('ALTER TABLE plan.activities_milestones DROP COLUMN IF EXISTS response')