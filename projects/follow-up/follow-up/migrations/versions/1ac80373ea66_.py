"""empty message

Revision ID: 1ac80373ea66
Revises: aae92fa64da0
Create Date: 2025-04-10 16:56:48.210098

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '1ac80373ea66'
down_revision = 'aae92fa64da0'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""ALTER TABLE initiative ALTER COLUMN axis_id DROP NOT NULL;""")

def downgrade():
    op.execute("""ALTER TABLE initiative ALTER COLUMN axis_id SET NOT NULL;""")

