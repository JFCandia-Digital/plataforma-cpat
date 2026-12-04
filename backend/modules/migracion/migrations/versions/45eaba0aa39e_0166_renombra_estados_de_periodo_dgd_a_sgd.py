"""0166_renombra estados de periodo DGD a SGD

Los estados 6 y 7 de cpat.estado_periodos pasan a "Habilitado por la SGD" y
"Cerrado por la SGD". La 0068 (496c902b88e2) los creó con "DGD", término
deprecado; el backend y el front comparan con los nombres SGD.

En los ambientes que ya tienen los nombres SGD el update no cambia nada.

Revision ID: 45eaba0aa39e
Revises: b037539a2cf6
Create Date: 2026-12-03 14:59:26.571018

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = "45eaba0aa39e"
down_revision = "b037539a2cf6"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("UPDATE cpat.estado_periodos SET estado = 'Habilitado por la SGD' WHERE id = 6")
    op.execute("UPDATE cpat.estado_periodos SET estado = 'Cerrado por la SGD' WHERE id = 7")


def downgrade():
    # Sin cambios: volver a "DGD" reintroduciría el nombre deprecado.
    pass
