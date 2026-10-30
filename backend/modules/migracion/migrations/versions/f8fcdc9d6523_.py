"""empty message

Revision ID: f8fcdc9d6523
Revises: d7f97f05ab69
Create Date: 2026-08-11 09:55:10.350028

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "f8fcdc9d6523"
down_revision = "d7f97f05ab69"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" UPDATE cpat.modulos SET url_path='home' WHERE id=1; """)


def downgrade():
    pass
