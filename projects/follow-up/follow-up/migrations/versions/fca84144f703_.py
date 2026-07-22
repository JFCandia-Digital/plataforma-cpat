"""empty message

Revision ID: fca84144f703
Revises: 45f2ed57cf64
Create Date: 2026-04-09 09:22:20.926071

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'fca84144f703'
down_revision = '45f2ed57cf64'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" ALTER TABLE history.plans_history ADD COLUMN IF NOT EXISTS score_oae jsonb NULL; """)

    op.execute(""" ALTER TABLE history.plans_history ALTER COLUMN plan_metadata TYPE jsonb USING plan_metadata::jsonb; """)

    op.execute(""" ALTER TABLE history.forms_history ALTER COLUMN law_metadata TYPE jsonb USING law_metadata::jsonb; """)

    op.execute(""" ALTER TABLE history.forms_history ALTER COLUMN form_metadata TYPE jsonb USING form_metadata::jsonb; """)

def downgrade():
    pass
