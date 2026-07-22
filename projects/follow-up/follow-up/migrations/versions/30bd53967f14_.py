"""empty message

Revision ID: 30bd53967f14
Revises: bd4af958a010
Create Date: 2026-03-10 12:53:25.892853

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '30bd53967f14'
down_revision = 'bd4af958a010'
branch_labels = None
depends_on = None

def upgrade():
    op.execute('ALTER TABLE "plan"."activities_milestones" ADD COLUMN IF NOT EXISTS "updated_by" UUID')
    op.execute('ALTER TABLE "plan"."activities_milestones" ADD COLUMN IF NOT EXISTS "status" VARCHAR')
    op.execute('ALTER TABLE "plan"."activities_milestones" ADD COLUMN IF NOT EXISTS "not_applicable" BOOLEAN')
    op.execute('ALTER TABLE "plan"."activities_milestones" ADD COLUMN IF NOT EXISTS "response" JSONB')
    


def downgrade():
    op.drop_column('activities_milestones', 'response', schema='plan')
    op.drop_column('activities_milestones', 'not_applicable', schema='plan')
    op.drop_column('activities_milestones', 'status', schema='plan')
    op.drop_column('activities_milestones', 'updated_by', schema='plan')