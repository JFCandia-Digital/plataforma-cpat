"""perfiles e instituciones

Revision ID: 4a8d92b9e470
Revises: 18f9fc744049
Create Date: 2023-06-12 16:13:36.973194

"""
from alembic import op
import sqlalchemy as sa
from data_migration.utils import load_data


# revision identifiers, used by Alembic.
revision = '4a8d92b9e470'
down_revision = '18f9fc744049'
branch_labels = None
depends_on = None


def upgrade() -> None:
    perfiles = op.create_table('perfiles',
                    sa.Column('id',sa.Integer, primary_key=True),
                    sa.Column('nombre',sa.String, nullable=False),
                    sa.Column('etiqueta',sa.String, nullable=False),
                    sa.Column('descripcion',sa.String, nullable=False),
                    sa.Column('restricciones',sa.Integer,nullable=False),
                    sa.Column('vistas',sa.String, nullable=False),
                    sa.Column('funciones',sa.String, nullable=False),
                    schema='cpat')
    
    usr_perfiles = op.create_table('usuarios_instituciones_perfiles',
                        sa.Column('rut',sa.Integer, sa.ForeignKey('cpat.usuarios.rut'),primary_key=True),
                        sa.Column('oae_id',sa.Integer, sa.ForeignKey('cpat.instituciones.id'),primary_key=True),
                        sa.Column('perfil_id',sa.Integer, sa.ForeignKey('cpat.perfiles.id'),primary_key=True),
                        schema='cpat')
    
    data = load_data('sql_scripts/data/perfiles.csv')
    op.bulk_insert(perfiles,data)
    data = load_data('sql_scripts/data/usuarios_perfiles.csv')
    op.bulk_insert(usr_perfiles,data)


def downgrade() -> None:
    op.drop_table('usuarios_instituciones_perfiles',schema='cpat')

    op.drop_table('perfiles',schema='cpat')
