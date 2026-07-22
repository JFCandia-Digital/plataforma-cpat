"""empty message

Revision ID: 0d7336c9ecea
Revises: 24e5efcd1f03
Create Date: 2026-01-07 13:15:24.089592

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0d7336c9ecea'
down_revision = '24e5efcd1f03'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        ALTER TABLE report.reports
        ADD CONSTRAINT reports_label_unique UNIQUE (label);
    """)

def downgrade():
    op.execute("""
        ALTER TABLE report.reports
        DROP CONSTRAINT reports_label_unique;
    """)