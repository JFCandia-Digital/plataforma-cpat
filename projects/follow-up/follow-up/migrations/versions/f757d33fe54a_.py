"""empty message

Revision ID: f757d33fe54a
Revises: d4cf81545ccb
Create Date: 2026-06-16 15:48:06.754717

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f757d33fe54a'
down_revision = 'd4cf81545ccb'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" drop view if exists plan.v_estimated_costs; """)

    op.execute(""" drop view if exists plan.v_responsible_area; """)

    op.execute(""" ALTER TABLE plan.plan_catalogs ALTER COLUMN des_table TYPE text USING des_table::text; """)

    op.execute(""" CREATE OR REPLACE VIEW plan.v_estimated_costs
        AS SELECT cod_table AS id,
            des_table AS text
           FROM plan.plan_catalogs
          WHERE rel_table = 2
          ORDER BY sequence;
          """)

    op.execute(""" CREATE OR REPLACE VIEW plan.v_responsible_area
        AS SELECT cod_table AS id,
            des_table AS text
           FROM plan.plan_catalogs
          WHERE rel_table = 1
          ORDER BY sequence;
        """)

def downgrade():
    pass
