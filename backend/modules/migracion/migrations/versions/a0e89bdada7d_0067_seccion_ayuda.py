"""0067 seccion ayuda

Revision ID: a0e89bdada7d
Revises: 9b32e1f3a307
Create Date: 2023-09-04 13:25:51.167556

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "a0e89bdada7d"
down_revision = "9b32e1f3a307"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "faq",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("question", sa.String(255), nullable=False),
        sa.Column("answer", sa.String(1300), nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False),
        schema="cpat",
    )

    op.execute("""
                INSERT INTO cpat.faq (question, answer, is_active)
                VALUES ('¿Pregunta 1?', 'Lorem ipsum dolor sit amet, consectetur adipiscing elit.', true)
                """)
    op.execute("""
                INSERT INTO cpat.faq (question, answer, is_active)
                VALUES ('¿Pregunta 2?', 'Lorem ipsum dolor sit amet, consectetur adipiscing elit.', true)
               """)
    op.execute("""
                INSERT INTO cpat.faq (question, answer, is_active)
                VALUES ('¿Pregunta 3?', 'Lorem ipsum dolor sit amet, consectetur adipiscing elit.', true)
                """)

    op.create_table(
        "manuales",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("doc_type", sa.String(255), nullable=False),
        sa.Column("size_mb", sa.Integer, nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False, default=True),
        schema="cpat",
    )

    op.execute(f"""
                INSERT INTO cpat.manuales (id, name, doc_type, size_mb, is_active)
                VALUES (1, 'Manual 1', 'pdf', 10, true)
                """)

    op.create_table(
        "help_desk",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("content", sa.String(1300), nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False),
        schema="cpat",
    )

    op.execute("""
                INSERT INTO cpat.help_desk (title, content, is_active)
                VALUES ('Mail mesa de ayuda', 'ayuda@dgl.go.col', true)
                """)


def downgrade() -> None:
    pass
