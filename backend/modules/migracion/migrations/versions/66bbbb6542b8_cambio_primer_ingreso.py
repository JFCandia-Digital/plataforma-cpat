"""cambio_primer_ingreso

Revision ID: 66bbbb6542b8
Revises: ca608fb302eb
Create Date: 2023-10-08 14:56:39.530809

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "66bbbb6542b8"
down_revision = "ca608fb302eb"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("alter table cpat.usuarios drop column primer_ingreso;")

    op.execute("alter table cpat.usuarios_instituciones_perfiles add column primer_ingreso boolean default false;")


def downgrade() -> None:
    op.execute("alter table cpat.usuarios add column primer_ingreso boolean default false;")

    op.execute("alter table cpat.usuarios_instituciones_perfiles drop column primer_ingreso;")
