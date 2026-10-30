"""validar_enviar periodos

PATCH /periodos/<id>/oaes (enviar, aprobar o rechazar el periodo de una
institución) exige el permiso validar_enviar. Se habilita en Inicio
(modulos.id=1) para el CTD (perfil 2) y la Autoridad (perfil 3), y en
Gestión (modulos.id=3) para el Administrador (perfil 1). Antes era NULL.

Revision ID: e17fbdb43b5e
Revises: 8e26bc3911e2
Create Date: 2026-10-20 12:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "e17fbdb43b5e"
down_revision = "8e26bc3911e2"
branch_labels = None
depends_on = None

FILAS = """
    (modulo_id = 1 AND perfil_id IN (2, 3))
    OR (modulo_id = 3 AND perfil_id = 1)
"""


def upgrade():
    op.execute(f""" UPDATE cpat.accesos SET validar_enviar = true WHERE {FILAS}; """)


def downgrade():
    op.execute(f""" UPDATE cpat.accesos SET validar_enviar = NULL WHERE {FILAS}; """)
