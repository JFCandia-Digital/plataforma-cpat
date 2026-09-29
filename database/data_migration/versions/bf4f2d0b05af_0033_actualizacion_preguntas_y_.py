"""0033 actualizacion preguntas y alterativas

Revision ID: bf4f2d0b05af
Revises: 83511536cff0
Create Date: 2023-07-31 10:50:26.609881

"""
from alembic import op
import sqlalchemy as sa
from data_migration.utils import upsert_from


# revision identifiers, used by Alembic.
revision = 'bf4f2d0b05af'
down_revision = '83511536cff0'
branch_labels = None
depends_on = None

target_schema = 'cpat'

def upgrade() -> None:
    upsert_from('sql_scripts/data/preguntas_notificaciones.csv','preguntas',target_schema,'id_pregunta')
    #Alternativas
    upsert_from('sql_scripts/data/alternativas_preg_notif.csv',
                'alternativas',
                target_schema,
                'id_alternativa',
                fill_null_cols=['id_siguiente_pregunta'])
    
    op.execute("update cpat.preguntas set aplicacion='pa_tramite' where id_pregunta in (6, 68,69) ")

    op.execute("update cpat.preguntas set tipo_respuesta_render='radio-button' where id_pregunta in ( 37, 23 ) ")

    op.execute("update cpat.alternativas set id_preguntas_hijas = '[73]' where id_alternativa = 129 ")

    op.execute("update cpat.alternativas set id_preguntas_hijas = '[74]' where id_alternativa = 130 ")
    #Orden de la pregunta 26y 27 que están al revés
    op.execute("update cpat.preguntas set secuencia = 140 where id_pregunta = 26")

    op.execute("update cpat.preguntas set secuencia = 146 where id_pregunta = 27")

    #Pregunta ya no es dependiente
    op.execute("update cpat.preguntas set id_pregunta_padre = 0 where id_pregunta in (26,27)")

    #Tabla para alternativas solo lectura y preseleccionadas.
    op.add_column('alternativas',sa.Column('solo_lectura',sa.Boolean,default=False),schema=target_schema)

    op.add_column('alternativas',sa.Column('valor_defecto',sa.String(),nullable=True),schema=target_schema)


def downgrade() -> None:
    op.execute('delete from cpat.alternativas where id_pregunta in (73,74)')

    op.execute('delete from cpat.preguntas where id_pregunta in (73,74)')

    op.drop_column('alternativas','solo_lectura',schema=target_schema)

    op.drop_column('alternativas','valor_defecto',schema=target_schema)