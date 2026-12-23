"""0179_anular_reportes_invitado_general

Anula (activo=false) los reportes que el perfil Invitado General (perfiles.id=6)
tenía asignados en reportes_perfiles, sin borrar las filas: 7, 18, 21, 22, 23
y 24. Va antes de 0180, que le asigna el reporte Estado de avance.

Revision ID: 280bdbd78647
Revises: 674b58409007
Create Date: 2026-12-23 16:02:02.437198

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '280bdbd78647'
down_revision = '674b58409007'
branch_labels = None
depends_on = None

PERFIL_INVITADO_GENERAL = 6
REPORTES = (7, 18, 21, 22, 23, 24)


def upgrade():
    op.execute(f"""
        UPDATE cpat.reportes_perfiles
        SET activo = false
        WHERE id_perfil = {PERFIL_INVITADO_GENERAL} AND id_reporte IN {REPORTES};
    """)


def downgrade():
    op.execute(f"""
        UPDATE cpat.reportes_perfiles
        SET activo = true
        WHERE id_perfil = {PERFIL_INVITADO_GENERAL} AND id_reporte IN {REPORTES};
    """)
