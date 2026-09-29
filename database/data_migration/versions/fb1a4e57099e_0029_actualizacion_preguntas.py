"""0029 actualizacion preguntas

Revision ID: fb1a4e57099e
Revises: 75589be1ec0d
Create Date: 2023-07-20 22:45:37.052532

"""
from alembic import op
import sqlalchemy as sa
from pypika import PostgreSQLQuery as Query
from pypika import Table as _Table
from data_migration.utils import load_data,upsert_from

# revision identifiers, used by Alembic.
revision = 'fb1a4e57099e'
down_revision = '75589be1ec0d'
branch_labels = None
depends_on = None

target_schema = 'cpat'

def upgrade() -> None:
    
    backup()
    op.alter_column('preguntas','accion',new_column_name='acciones',type_=sa.String(),schema=target_schema)
    
    
    upsert_from('sql_scripts/data/preguntas_2.csv','preguntas',target_schema,'id_pregunta')
        
    data = load_data('sql_scripts/data/preguntas_2.csv')
    lista_ids = [ row['id_pregunta'] for row in data ]
    preguntas = _Table('preguntas',schema=target_schema)
    query = Query.from_(preguntas).delete()
    query = query.where( preguntas.id_pregunta.notin(lista_ids) )
    print(query.get_sql())

def downgrade() -> None:
    
    op.alter_column('preguntas','acciones',new_column_name='accion',type_=sa.String(),schema=target_schema)
    


def backup():
    backup_table = f"preguntas_{revision}"
    op.create_table(
        f'{backup_table}',
        sa.Column('id_pregunta', sa.Integer, primary_key=True ),
        sa.Column('pregunta',sa.String, nullable=True),
        sa.Column('tooltip_descripcion',sa.String, nullable=True),
        sa.Column('id_tipo_respuesta',sa.Integer, nullable=True),
        sa.Column('tipo_validacion',sa.String, nullable=True),
        sa.Column('activo',sa.Boolean, nullable=True),
        sa.Column('id_pregunta_padre',sa.Integer, nullable=True),
        sa.Column('seccion',sa.String, nullable=True),
        sa.Column('etiqueta_pregunta',sa.String, nullable=True),
        sa.Column('acciones',sa.String, nullable=True),
        sa.Column('aplicacion',sa.String, nullable=True),
        sa.Column('fecha_creacion',sa.DateTime, nullable=True),
        sa.Column('fecha_actualizacion',sa.DateTime, nullable=True),
        sa.Column('tipo_respuesta_render',sa.String, nullable=True),
        sa.Column('secuencia',sa.Integer, nullable=True),
        schema='cpat'
    )

    op.execute(F'INSERT INTO {target_schema}.{backup_table} SELECT * FROM {target_schema}.preguntas')