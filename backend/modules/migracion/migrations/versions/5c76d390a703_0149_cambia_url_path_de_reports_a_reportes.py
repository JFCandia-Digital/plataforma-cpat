"""0149_cambia url_path de reports a reportes en cpat.modulos

Revision ID: 5c76d390a703
Revises: fddc8e2ac7c0
Create Date: 2026-11-17 17:22:18.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '5c76d390a703'
down_revision = 'fddc8e2ac7c0'
branch_labels = None
depends_on = None


def upgrade():
    # La ruta /reports del front chocaba con el prefijo /reports del API al recargar la página
    op.execute(""" UPDATE cpat.modulos SET url_path='reportes' WHERE url_path='reports'; """)


def downgrade():
    op.execute(""" UPDATE cpat.modulos SET url_path='reports' WHERE url_path='reportes'; """)
