"""0171_merge de las dos 0166

Une las dos ramas que salen de b037539a2cf6 para que la cadena tenga un solo
head (apply.py no migra si hay más de uno):
- 45eaba0aa39e: 0166, renombra los estados de período DGD a SGD.
- 6b7bc33ec55e: 0170, fin de la cadena 0166-0170 de la API pública
  (cpat.v_registros y cpat.f_transacciones_api).

No cambia el esquema.

Revision ID: 1353bfad7560
Revises: 6b7bc33ec55e, 45eaba0aa39e
Create Date: 2026-12-07 10:00:00.000000

"""


# revision identifiers, used by Alembic.
revision = "1353bfad7560"
down_revision = ("6b7bc33ec55e", "45eaba0aa39e")
branch_labels = None
depends_on = None


def upgrade():
    # Vacía a propósito: solo une las dos ramas en un head; los cambios están en sus migraciones.
    pass


def downgrade():
    # Vacía a propósito: al bajar se vuelve a las dos ramas, que no requieren deshacer nada aquí.
    pass
