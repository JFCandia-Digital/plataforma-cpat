"""empty message

Revision ID: 99f9e782a56b
Revises: d2df36a5f55e
Create Date: 2026-06-25 17:51:51.681235

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '99f9e782a56b'
down_revision = 'd2df36a5f55e'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE VIEW plan.v_postponed_description AS
        SELECT 
            cod_table AS id, 
            des_table AS text 
        FROM plan.plan_catalogs pc 
        WHERE pc.rel_table = 6 
        ORDER BY pc."sequence";
    """)


def downgrade():
    op.execute("""
        DROP VIEW IF EXISTS plan.v_postponed_description;
    """)