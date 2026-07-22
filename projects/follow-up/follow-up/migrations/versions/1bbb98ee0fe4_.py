"""empty message

Revision ID: 1bbb98ee0fe4
Revises: 12fa97673124
Create Date: 2025-04-16 17:49:09.593204

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '1bbb98ee0fe4'
down_revision = '12fa97673124'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        ALTER TABLE public.initiative 
        ALTER COLUMN "type" DROP NOT NULL,
        ALTER COLUMN "type" SET DEFAULT NULL;
    """)

def downgrade():
    op.execute("""
        ALTER TABLE public.initiative 
        ALTER COLUMN "type" SET NOT NULL,
        ALTER COLUMN "type" DROP DEFAULT;
    """)
