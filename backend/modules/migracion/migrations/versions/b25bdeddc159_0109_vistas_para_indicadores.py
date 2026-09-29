"""0109 Vistas para indicadores

Revision ID: b25bdeddc159
Revises: 13e890a986cd
Create Date: 2023-10-25 18:11:27.572864

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b25bdeddc159'
down_revision = '13e890a986cd'
branch_labels = None
depends_on = None


def upgrade() -> None:
    
      op.execute(
        """
          create or replace view cpat.tramites_totales as
            select p.id_institucion , p.id  from cpat.proc_tramites_digitales p 
            union
            select pa.id_institucion , pa.id  as total from cpat.procedimiento_administrativo pa 
            join cpat.respuestas r on pa.id = r.id_procedimiento 
            where pa.tipo_procedimiento = 'TR' 
            and (r.id_pregunta = 23 and r.id_alternativa = 88) 
            and (pa.tipo_procedimiento = 'TR' and pa.estado in ('Pendiente', 'Completado'))
        """
    )

def downgrade() -> None:
    op.execute("drop view cpat.tramites_totales")
