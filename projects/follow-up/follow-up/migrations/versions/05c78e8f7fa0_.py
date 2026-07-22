"""empty message

Revision ID: 05c78e8f7fa0
Revises: 553eb27292ae
Create Date: 2026-02-26 17:34:54.499168

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '05c78e8f7fa0'
down_revision = '553eb27292ae'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" ALTER TABLE plan.activities_milestones ADD COLUMN type_milestone TEXT DEFAULT NULL;""")

def downgrade():
    op.execute(""" ALTER TABLE plan.activities_milestones DROP COLUMN type_milestone; """)
