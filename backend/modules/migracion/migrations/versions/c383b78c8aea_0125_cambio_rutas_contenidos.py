"""0125 cambio rutas contenidos

Revision ID: c383b78c8aea
Revises: c352ddf50ce2
Create Date: 2023-11-21 21:13:32.467818

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "c383b78c8aea"
down_revision = "c352ddf50ce2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "update cpat.rutas set ruta = '/contenidos/download_file_url' where ruta = '/contenidos/documentos/download_file_url';"
    )
    op.execute(
        "update cpat.rutas set ruta = '/contenidos/upload_file_url' where ruta = '/contenidos/documentos/upload_file_url';"
    )
    op.execute("update cpat.rutas set ruta = '/contenidos/documentos*' where ruta = '/contenidos/documentos';")


def downgrade() -> None:
    op.execute(
        "update cpat.rutas set ruta = '/contenidos/documentos/download_file_url' where ruta = '/contenidos/download_file_url';"
    )
    op.execute(
        "update cpat.rutas set ruta = '/contenidos/documentos/upload_file_url' where ruta = '/contenidos/upload_file_url';"
    )
    op.execute("update cpat.rutas set ruta = '/contenidos/documentos' where ruta = '/contenidos/documentos*';")
