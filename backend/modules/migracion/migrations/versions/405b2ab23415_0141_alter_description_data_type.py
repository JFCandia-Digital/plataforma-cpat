"""0141 alter description data type

Revision ID: 405b2ab23415
Revises: 47f249c6bd14
Create Date: 2024-01-11 09:54:47.968265

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "405b2ab23415"
down_revision = "47f249c6bd14"
branch_labels = None
depends_on = None

schema = "cpat"


def upgrade() -> None:
    # Change the data type of the column 'descripcion' of procedimiento_administrativo table
    # from VARCHAR (with no character limit) to TEXT
    op.execute(
        f"""
        ALTER TABLE {schema}.procedimiento_administrativo
        ALTER COLUMN descripcion TYPE TEXT;
        """
    )


def downgrade() -> None:
    op.execute(
        f"""
        ALTER TABLE {schema}.procedimiento_administrativo
        ALTER COLUMN descripcion TYPE VARCHAR;
        """
    )
