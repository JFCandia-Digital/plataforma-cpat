"""empty message

Revision ID: 2d089b777a82
Revises: 71bf2aecf93a
Create Date: 2026-07-23 17:19:04.076024

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "2d089b777a82"
down_revision = "71bf2aecf93a"
branch_labels = None
depends_on = None


def upgrade():
    # El id 11 no está en los CSV. En cert ya existía. Sin esta fila el
    # permiso de estadísticas no tiene módulo al que apuntar.
    op.execute(
        """
        INSERT INTO cpat.modulos (id, modulo, mostrar, url_path)
        SELECT 11, 'Estadísticas', true, 'statistics'
        WHERE NOT EXISTS (SELECT 1 FROM cpat.modulos WHERE id = 11);
        """
    )
    op.execute(""" UPDATE cpat.modulos SET url_path='home' WHERE id=1; """)
    op.execute(""" UPDATE cpat.modulos SET url_path='team' WHERE id=2; """)
    op.execute(""" UPDATE cpat.modulos SET url_path='management' WHERE id=3; """)
    op.execute(""" UPDATE cpat.modulos SET url_path='records' WHERE id=4; """)
    op.execute(""" UPDATE cpat.modulos SET url_path='transactions' WHERE id=5; """)
    op.execute(""" UPDATE cpat.modulos SET url_path='reports' WHERE id=6; """)
    op.execute(""" UPDATE cpat.modulos SET url_path='resources' WHERE id=7; """)
    op.execute(""" UPDATE cpat.modulos SET url_path='help' WHERE id=8; """)
    op.execute(""" UPDATE cpat.modulos SET modulo='Estadísticas', url_path='statistics' WHERE id=11; """)
    op.execute(""" DELETE FROM cpat.accesos WHERE modulo_id in (9,10); """)


def downgrade():
    pass
