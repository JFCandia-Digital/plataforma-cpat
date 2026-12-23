"""0180_agregar_estado_de_avance_a_invitado_general

Da acceso al reporte Estado de avance (reportes.id=8, acrónimo PS) al perfil
Invitado General (perfiles.id=6). El reporte es solo_admin, y esos reportes
ya se permiten al Invitado General; solo faltaba la fila en reportes_perfiles.

Revision ID: 69e06f55a63b
Revises: 280bdbd78647
Create Date: 2026-12-23 13:23:52.677101

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '69e06f55a63b'
down_revision = '280bdbd78647'
branch_labels = None
depends_on = None

REPORTE_ESTADO_DE_AVANCE = 8
PERFIL_INVITADO_GENERAL = 6


def upgrade():
    # Las filas se cargaron con id explícito y la secuencia quedó atrás (en local
    # va en 1 con id máximo 31). Se alinea para que el INSERT no choque.
    op.execute("""
        SELECT setval(
            'cpat.reportes_perfiles_id_seq',
            COALESCE((SELECT MAX(id) FROM cpat.reportes_perfiles), 0) + 1,
            false
        );
    """)
    # Se omite si el perfil ya tiene fila para el reporte.
    op.execute(f"""
        INSERT INTO cpat.reportes_perfiles(id_reporte, id_perfil, activo)
        SELECT {REPORTE_ESTADO_DE_AVANCE}, {PERFIL_INVITADO_GENERAL}, true
        WHERE NOT EXISTS (
            SELECT 1 FROM cpat.reportes_perfiles
            WHERE id_reporte = {REPORTE_ESTADO_DE_AVANCE} AND id_perfil = {PERFIL_INVITADO_GENERAL}
        );
    """)


def downgrade():
    op.execute(f"""
        DELETE FROM cpat.reportes_perfiles
        WHERE id_reporte = {REPORTE_ESTADO_DE_AVANCE} AND id_perfil = {PERFIL_INVITADO_GENERAL};
    """)
