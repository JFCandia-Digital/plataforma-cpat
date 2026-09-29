"""transacciones

Revision ID: c2eecac3a261
Revises: cb515e25c506
Create Date: 2023-06-12 17:14:35.554875

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from data_migration.utils import load_data

# revision identifiers, used by Alembic.
revision = 'c2eecac3a261'
down_revision = 'cb515e25c506'
branch_labels = None
depends_on = None


def upgrade() -> None:
     op.create_table(
        'archivo_transacciones',
        sa.Column('nombre_archivo', UUID(),nullable=False),
        sa.Column('nombre_original', sa.String(255), nullable=False),
        sa.Column('oae', sa.Integer, sa.ForeignKey('cpat.instituciones.id'), primary_key=True),
        sa.Column('rut', sa.Integer, nullable=False),
        sa.Column('fecha_subida', sa.DateTime, nullable=False),
        schema='cpat')
     
     calendario = op.create_table(
        'calendario',
        sa.Column('id', sa.Integer, primary_key=True),   
        sa.Column('mes', sa.String(20), nullable=False),
        schema='cpat')
     
     op.create_table(
        'transacciones',
        sa.Column('id', UUID()),
        sa.Column('codigo_procedimiento', sa.String,primary_key=True), 
        sa.Column('nombre_procedimiento', sa.String(255), nullable=True),
        sa.Column('oae', sa.Integer,sa.ForeignKey('cpat.instituciones.id'),primary_key=True),
        sa.Column('canal', sa.Integer,primary_key=True),
        sa.Column('anio', sa.Integer, primary_key=True),
        sa.Column('mes', sa.Integer,sa.ForeignKey('cpat.calendario.id'), primary_key=True),
        sa.Column('cantidad', sa.Integer, nullable=False),
        sa.Column('fecha_creacion', sa.DateTime, nullable=False),
        sa.Column('fecha_actualizacion', sa.DateTime, nullable=False),

        schema='cpat')
     
     op.create_unique_constraint('unq_trx_institucion', 'transacciones', ['oae'], schema='cpat')

     data = load_data('sql_scripts/data/calendario.csv')
     op.bulk_insert(calendario,data)


def downgrade() -> None:
    op.drop_table('transacciones',schema='cpat')

    op.drop_table('calendario',schema='cpat')

    op.drop_table('archivo_transacciones',schema='cpat')
