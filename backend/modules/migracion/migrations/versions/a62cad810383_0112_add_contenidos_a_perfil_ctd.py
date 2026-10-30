"""0112 Add Contenidos a perfil CTD

Revision ID: a62cad810383
Revises: 94381280846f
Create Date: 2023-11-02 17:28:23.793922

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "a62cad810383"
down_revision = "94381280846f"
branch_labels = None
depends_on = None


def upgrade() -> None:
    #  contenidos/documentos llevarlo a modulo 7
    op.execute("""
        update cpat.rutas 
        set modulo_id = 7 where ruta = '/contenidos/documentos';

        update cpat.rutas 
        set politicas='contents,home' where  modulo_id = 7 and ruta = '/contenidos/documentos'
    """)
    # Download para el CTD llevarlo a modulo de recursos
    op.execute("""
        update cpat.rutas 
        set modulo_id = 7 where ruta = '/contenidos/documentos/download_file_url';

        update cpat.rutas 
        set politicas='contents,home' where modulo_id = 7 and ruta = '/contenidos/documentos/download_file_url';
    """)


def downgrade() -> None:
    pass
