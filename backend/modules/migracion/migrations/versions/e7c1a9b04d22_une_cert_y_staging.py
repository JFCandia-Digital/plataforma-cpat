"""une la cadena de cert con la de staging

Cert reescribe las funciones de reportes desde a3c7e91f5b2d.
Staging agrega en c4e8a1b27f30 columnas que cert ya tiene.
Sin este cruce el arranque ve dos heads y no migra.

Revision ID: e7c1a9b04d22
Revises: b466270e1dd9, c4e8a1b27f30
Create Date: 2026-11-09 08:40:00.000000

"""

revision = "e7c1a9b04d22"
down_revision = ("b466270e1dd9", "c4e8a1b27f30")
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
