"""empty message

Revision ID: 8896f3fb492e
Revises: 0f0513ea9cc5
Create Date: 2025-11-25 10:51:17.431627

"""
from alembic import op

# revision identifiers, used by Alembic.
revision = '8896f3fb492e'
down_revision = '0f0513ea9cc5'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" ALTER TABLE law DROP COLUMN user_id; """)
    op.execute(""" ALTER TABLE law ADD COLUMN users JSONB NULL; """)

def downgrade():
    op.execute(""" ALTER TABLE law DROP COLUMN users; """)
    op.execute(""" ALTER TABLE law ADD COLUMN user_id UUID NULL; """)