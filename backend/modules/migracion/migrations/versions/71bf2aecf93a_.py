"""empty message

Revision ID: 71bf2aecf93a
Revises: 30d97ecce7f6
Create Date: 2026-07-23 17:11:04.671594

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "71bf2aecf93a"
down_revision = "30d97ecce7f6"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" ALTER TABLE cpat.modulos ADD url_path varchar(150) DEFAULT NULL; """)


def downgrade():
    op.execute(""" ALTER TABLE cpat.modulos DROP COLUMN url_path  """)
