"""usuarios instituciones

Revision ID: 18f9fc744049
Revises: 
Create Date: 2023-06-12 15:40:07.395211

"""
from alembic import op
from data_migration.utils import load_data,correct_bool
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '18f9fc744049'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    usuarios = op.create_table('usuarios',
        sa.Column('rut',sa.Integer, primary_key=True),
        sa.Column('digito_verificador',sa.String, nullable=False),
        sa.Column('nombres',sa.String, nullable=False),   
        sa.Column('apellidos',sa.String, nullable=False),
        sa.Column('fecha_creacion',sa.DateTime, nullable=False),      
        sa.Column('fecha_actualizacion',sa.DateTime, nullable=False),
        sa.Column('estado', sa.Boolean),
        schema='cpat'       
        )
    
    instituciones = op.create_table('instituciones',
        sa.Column('id',sa.Integer, primary_key=True),
        sa.Column('codigo',sa.String, nullable=False),
        sa.Column('descripcion',sa.String, nullable=False),
        sa.Column('fecha_inicio',sa.DateTime, nullable=False),
        sa.Column('tipo',sa.String,nullable=False),
        sa.Column('padre',sa.Integer, nullable=False),
        sa.Column('vigente',sa.Boolean, nullable=False),
        sa.Column('fecha_actualizacion',sa.DateTime, nullable=False),
        schema='cpat')
    
    data = load_data('sql_scripts/data/usuarios_data.csv')
    data = correct_bool(data,'estado')  
    op.bulk_insert(usuarios,data)
    #Load instituciones
    data = load_data('sql_scripts/data/instituciones.csv')
    data = correct_bool(data,'vigente')  
    op.bulk_insert(instituciones,data)



 

def downgrade() -> None:

    op.drop_table('instituciones',schema='cpat')
    
    op.drop_table('usuarios',schema='cpat')
