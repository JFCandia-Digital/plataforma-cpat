"""delete_tablas_pa

Revision ID: 5940393fc76a
Revises: a0e89bdada7d
Create Date: 2023-09-04 15:19:05.970267

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '5940393fc76a'
down_revision = 'a0e89bdada7d'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_table('tipo_procedimiento',schema='cpat')
    op.drop_table('tipo_respuesta',schema='cpat')

def downgrade() -> None:
    op.create_table('tipo_procedimiento',
                        sa.Column('id_tipo_procedimiento',sa.Integer, primary_key=True),
                        sa.Column('nombre_registro',sa.String, nullable=False),
                        sa.Column('descripcion',sa.String, nullable=False),
                        sa.Column('activo',sa.Boolean,nullable=False),
                        sa.Column('fecha_creacion',sa.DateTime(), nullable=False),
                        sa.Column('fecha_actualizacion',sa.DateTime(), nullable=False),
                        schema='cpat')
    
    op.create_table('tipo_respuesta',
                        sa.Column('id_tipo_respuesta',sa.Integer, primary_key=True),
                        sa.Column('tipo_opcion',sa.String, nullable=False),
                        sa.Column('descripcion',sa.String, nullable=False),
                        sa.Column('activo',sa.Boolean,nullable=False),
                        sa.Column('fecha_creacion',sa.DateTime(), nullable=False),
                        sa.Column('fecha_actualizacion',sa.DateTime(), nullable=False),
                        schema='cpat')
    