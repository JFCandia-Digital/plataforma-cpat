"""0114 Merge ramas y update tabla rutas

Revision ID: 978f06d538f0
Revises: aed5eaa5f532
Create Date: 2023-11-02 17:56:23.141122

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "978f06d538f0"
down_revision = "aed5eaa5f532"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # contenidos/documentos llevarlo a modulo 7
    op.execute("""
        update cpat.rutas 
        set modulo_id = 7 where ruta = '/contenidos/documentos';

        update cpat.rutas 
        set politicas='contents,home' where  modulo_id = 7 and ruta = '/contenidos/documentos';
    """)

    # -- Download para el CTD llevarlo a modulo de recursos
    op.execute(
        """
        update cpat.rutas 
        set modulo_id = 7 where ruta = '/contenidos/documentos/download_file_url';

        update cpat.rutas 
        set politicas='contents,home' where modulo_id = 7 and ruta = '/contenidos/documentos/download_file_url';
        """
    )


def downgrade() -> None:
    pass
