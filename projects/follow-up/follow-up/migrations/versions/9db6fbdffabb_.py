"""empty message

Revision ID: 9db6fbdffabb
Revises: cd02d344bec7
Create Date: 2025-03-20 09:30:46.995147

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '9db6fbdffabb'
down_revision = 'cd02d344bec7'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""ALTER TABLE section ADD COLUMN sequence int4;""")

def downgrade():
    op.execute("""ALTER TABLE section DROP COLUMN sequence;""")
