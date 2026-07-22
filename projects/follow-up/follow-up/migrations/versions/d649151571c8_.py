"""empty message

Revision ID: d649151571c8
Revises: 9b948fa1b5ba
Create Date: 2026-07-15 15:58:30.038514

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'd649151571c8'
down_revision = '9b948fa1b5ba'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" UPDATE plan.plan_catalogs SET des_table='No finalizada' where  cod_table=2 and rel_table=4; """)


def downgrade():
    pass
