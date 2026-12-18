"""0176_casilla unica preguntas 37 73 74

Revision ID: 5ecb65eeb0c5
Revises: 54a063afa0e4
Create Date: 2026-12-16 14:50:38.506298

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '5ecb65eeb0c5'
down_revision = '54a063afa0e4'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        sa.text("""
            INSERT INTO cpat.alternativas (
                id_pregunta,
                id_alternativa,
                labels,
                orden_alternativa,
                index_alt,
                carga_hijo,
                id_preguntas_hijas
            )
            VALUES
                (37, 771, 'Notifica mediante Casilla Única', 4, 1, false, '[]'),
                (73, 773, 'Notifica mediante Casilla Única', 4, 1, false, '[]'),
                (74, 774, 'Notifica mediante Casilla Única', 4, 1, false, '[]')
            ON CONFLICT (id_alternativa) DO NOTHING;
        """)
    )


def downgrade():
    op.execute(
        sa.text("""
            DELETE FROM cpat.alternativas
            WHERE (id_pregunta = 37 AND id_alternativa = 771)
               OR (id_pregunta = 73 AND id_alternativa = 773)
               OR (id_pregunta = 74 AND id_alternativa = 774);
        """)
    )