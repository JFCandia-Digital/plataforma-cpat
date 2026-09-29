"""0056 modificaciones documentos_ayuda

Revision ID: 27eee0380be7
Revises: c6f8181cd870
Create Date: 2023-08-22 02:08:29.874842

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '27eee0380be7'
down_revision = 'c6f8181cd870'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Eliminar la columna id existente
    op.drop_column('doc_ayuda', 'id', schema='cpat')
    
    # Agregar una nueva columna id como clave primaria autoincremental
    op.add_column('doc_ayuda', sa.Column('id', sa.Integer, primary_key=True, autoincrement=True), schema='cpat')

    # Renombrar columnas
    op.alter_column('doc_ayuda', 'modificado_por', new_column_name='updated_by', schema='cpat')
    op.alter_column('doc_ayuda', 'titulo', new_column_name='title', schema='cpat')
    op.alter_column('doc_ayuda', 'contenido', new_column_name='content', schema='cpat')
    op.alter_column('doc_ayuda', 'fecha_actualizacion', new_column_name='last_update', schema='cpat')
    
    # Agregar nueva columna
    op.add_column('doc_ayuda', sa.Column('section', sa.String, nullable=True), schema='cpat')
    op.add_column('doc_ayuda', sa.Column('module', sa.String, nullable=True), schema='cpat')
    
    # Eliminar columnas que no se usan
    op.drop_column('doc_ayuda', 'pagina', schema='cpat')
    op.drop_column('doc_ayuda', 'creado_por', schema='cpat')
    op.drop_column('doc_ayuda', 'button_link', schema='cpat')
    op.drop_column('doc_ayuda', 'button_title', schema='cpat')
    op.drop_column('doc_ayuda', 'fecha_creacion', schema='cpat')

def downgrade() -> None:
    # Eliminar columnas nuevas
    op.drop_column('doc_ayuda', 'section', schema='cpat')
    op.drop_column('doc_ayuda', 'module', schema='cpat')
    op.drop_column('doc_ayuda', 'id', schema='cpat')

    # Agregar columnas eliminadas
    op.add_column('doc_ayuda', sa.Column('creado_por', sa.Integer, nullable=False), schema='cpat')
    op.add_column('doc_ayuda', sa.Column('pagina', sa.Integer, nullable=True), schema='cpat')
    op.add_column('doc_ayuda', sa.Column('fecha_creacion', sa.DateTime, nullable=False), schema='cpat')
    
    # Revertir cambios en columnas
    op.alter_column('doc_ayuda', 'updated_by', new_column_name='modificado_por', schema='cpat')
    op.alter_column('doc_ayuda', 'title', new_column_name='titulo', schema='cpat')
    op.alter_column('doc_ayuda', 'content', new_column_name='contenido', schema='cpat')
    op.alter_column('doc_ayuda', 'last_update', new_column_name='fecha_actualizacion', schema='cpat')
