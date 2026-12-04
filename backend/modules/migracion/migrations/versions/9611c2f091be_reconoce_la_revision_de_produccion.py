"""reconoce la revision que ya tiene la base de produccion

La base clonada esta marcada en 9611c2f091be. Ese id no estaba en el
repositorio, asi que alembic upgrade head se detiene antes de correr
cualquier archivo. El esquema ya tiene las columnas y tablas que el
codigo lee (periodos.nivel_notificacion, brechas_instituciones) y la
funcion f_chequeo_digital. Rehacer desde a3c7e91f5b2d la cadena de cert
volveria a archivar funciones que en esta base siguen en cpat.

Esta revision queda despues de e7c1a9b04d22 y no cambia objetos. Un dump
limpio de la production antigua trae esta misma marca y el esquema de la
166: apply.py, si falta modulos.url_path, devuelve la marca a 30d97ecce7f6
antes de upgrade head para que corran las migraciones 167-190.

Revision ID: 9611c2f091be
Revises: e7c1a9b04d22
Create Date: 2026-11-17 12:30:00.000000

"""

revision = "9611c2f091be"
down_revision = "e7c1a9b04d22"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Vacía a propósito: solo registra en la cadena la marca que ya tiene la base
    # de producción; su esquema ya tiene estos objetos, así que no hay nada que crear.
    pass


def downgrade() -> None:
    # Vacía a propósito: upgrade no cambió objetos, así que no hay nada que revertir;
    # bajar solo mueve la marca a e7c1a9b04d22.
    pass
