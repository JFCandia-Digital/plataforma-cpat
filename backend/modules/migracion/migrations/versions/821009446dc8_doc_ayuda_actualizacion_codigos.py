"""doc_ayuda actualizacion de codigos

Texto de ayuda (id 24) para la vista Gestión > Actualización de Códigos.

Revision ID: 821009446dc8
Revises: e17fbdb43b5e
Create Date: 2026-10-23 09:56:20.121000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "821009446dc8"
down_revision = "e17fbdb43b5e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        INSERT INTO cpat.doc_ayuda
        (updated_by, title, "content", last_update, is_active, id, "section", "module")
        VALUES(44444444, 'Actualización de Códigos', 'Desde esta sección el perfil Administrador puede actualizar el GESCODE con los códigos de procedimientos y sus últimas actualizaciones.', '2026-10-23 09:56:20.121', true, 24, 'Actualización GESCODE', 'Gestión');
        """
    )


def downgrade() -> None:
    op.execute("DELETE FROM cpat.doc_ayuda WHERE id = 24;")
