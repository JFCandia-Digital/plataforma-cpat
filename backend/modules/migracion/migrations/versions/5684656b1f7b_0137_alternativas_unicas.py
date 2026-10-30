"""0137 Alternativas unicas

Revision ID: 5684656b1f7b
Revises: 5e3d557b6d57
Create Date: 2023-12-26 14:31:43.969252

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "5684656b1f7b"
down_revision = "5e3d557b6d57"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # añadir nuevas alternativas
    op.execute(
        "insert into cpat.alternativas (id_pregunta,id_alternativa,labels,institucion,carga_hijo,id_siguiente_pregunta,descripcion,id_preguntas_hijas,acciones,valor_defecto,orden_alternativa,index_alt)values (1,261,'texto-libre','',FALSE,NULL,'','[]','','',1,1)"
    )
    op.execute(
        "insert into cpat.alternativas (id_pregunta,id_alternativa,labels,institucion,carga_hijo,id_siguiente_pregunta,descripcion,id_preguntas_hijas,acciones,valor_defecto,orden_alternativa,index_alt)values (2,262,'texto-libre','',FALSE,NULL,'','[]','','',1,1)"
    )
    op.execute(
        "insert into cpat.alternativas (id_pregunta,id_alternativa,labels,institucion,carga_hijo,id_siguiente_pregunta,descripcion,id_preguntas_hijas,acciones,valor_defecto,orden_alternativa,index_alt)values (3,263,'texto-libre','',FALSE,NULL,'','[]','','',1,1)"
    )
    op.execute(
        "insert into cpat.alternativas (id_pregunta,id_alternativa,labels,institucion,carga_hijo,id_siguiente_pregunta,descripcion,id_preguntas_hijas,acciones,valor_defecto,orden_alternativa,index_alt)values (5,264,'texto-libre','',FALSE,NULL,'','[]','','',1,1)"
    )
    op.execute(
        "insert into cpat.alternativas (id_pregunta,id_alternativa,labels,institucion,carga_hijo,id_siguiente_pregunta,descripcion,id_preguntas_hijas,acciones,valor_defecto,orden_alternativa,index_alt)values (9,265,'texto-libre','',FALSE,NULL,'','[]','','',1,1)"
    )
    op.execute(
        "insert into cpat.alternativas (id_pregunta,id_alternativa,labels,institucion,carga_hijo,id_siguiente_pregunta,descripcion,id_preguntas_hijas,acciones,valor_defecto,orden_alternativa,index_alt)values (10,266,'texto-libre','',FALSE,NULL,'','[]','','',1,1)"
    )
    op.execute(
        "insert into cpat.alternativas (id_pregunta,id_alternativa,labels,institucion,carga_hijo,id_siguiente_pregunta,descripcion,id_preguntas_hijas,acciones,valor_defecto,orden_alternativa,index_alt)values (13,267,'texto-libre','',FALSE,NULL,'','[]','','',1,1)"
    )
    op.execute(
        "insert into cpat.alternativas (id_pregunta,id_alternativa,labels,institucion,carga_hijo,id_siguiente_pregunta,descripcion,id_preguntas_hijas,acciones,valor_defecto,orden_alternativa,index_alt)values (17,268,'texto-libre','',FALSE,NULL,'','[]','','',1,1)"
    )
    op.execute(
        "insert into cpat.alternativas (id_pregunta,id_alternativa,labels,institucion,carga_hijo,id_siguiente_pregunta,descripcion,id_preguntas_hijas,acciones,valor_defecto,orden_alternativa,index_alt)values (24,269,'texto-libre','',FALSE,NULL,'','[]','','',1,1)"
    )
    op.execute(
        "insert into cpat.alternativas (id_pregunta,id_alternativa,labels,institucion,carga_hijo,id_siguiente_pregunta,descripcion,id_preguntas_hijas,acciones,valor_defecto,orden_alternativa,index_alt)values (30,270,'texto-libre','',FALSE,NULL,'','[]','','',1,1)"
    )
    op.execute(
        "insert into cpat.alternativas (id_pregunta,id_alternativa,labels,institucion,carga_hijo,id_siguiente_pregunta,descripcion,id_preguntas_hijas,acciones,valor_defecto,orden_alternativa,index_alt)values (60,271,'texto-libre','',FALSE,NULL,'','[]','','',1,1)"
    )
    op.execute(
        "insert into cpat.alternativas (id_pregunta,id_alternativa,labels,institucion,carga_hijo,id_siguiente_pregunta,descripcion,id_preguntas_hijas,acciones,valor_defecto,orden_alternativa,index_alt)values (61,272,'texto-libre','',FALSE,NULL,'','[]','','',1,1)"
    )
    op.execute(
        "insert into cpat.alternativas (id_pregunta,id_alternativa,labels,institucion,carga_hijo,id_siguiente_pregunta,descripcion,id_preguntas_hijas,acciones,valor_defecto,orden_alternativa,index_alt)values (62,273,'texto-libre','',FALSE,NULL,'','[]','','',1,1)"
    )
    op.execute(
        "insert into cpat.alternativas (id_pregunta,id_alternativa,labels,institucion,carga_hijo,id_siguiente_pregunta,descripcion,id_preguntas_hijas,acciones,valor_defecto,orden_alternativa,index_alt)values (65,274,'texto-libre','',FALSE,NULL,'','[]','','',1,1)"
    )
    op.execute(
        "insert into cpat.alternativas (id_pregunta,id_alternativa,labels,institucion,carga_hijo,id_siguiente_pregunta,descripcion,id_preguntas_hijas,acciones,valor_defecto,orden_alternativa,index_alt)values (68,275,'texto-libre','',FALSE,NULL,'','[]','','',1,1)"
    )
    op.execute(
        "insert into cpat.alternativas (id_pregunta,id_alternativa,labels,institucion,carga_hijo,id_siguiente_pregunta,descripcion,id_preguntas_hijas,acciones,valor_defecto,orden_alternativa,index_alt)values (69,276,'texto-libre','',FALSE,NULL,'','[]','','',1,1)"
    )
    op.execute(
        "insert into cpat.alternativas (id_pregunta,id_alternativa,labels,institucion,carga_hijo,id_siguiente_pregunta,descripcion,id_preguntas_hijas,acciones,valor_defecto,orden_alternativa,index_alt)values (72,277,'texto-libre','',FALSE,NULL,'','[]','','',1,1)"
    )
    op.execute(
        "insert into cpat.alternativas (id_pregunta,id_alternativa,labels,institucion,carga_hijo,id_siguiente_pregunta,descripcion,id_preguntas_hijas,acciones,valor_defecto,orden_alternativa,index_alt)values (90,278,'texto-libre','',FALSE,NULL,'','[]','','',1,1)"
    )

    # Setear todas las alternativas con index_alt = 1
    op.execute("update cpat.alternativas set index_alt = 1;")

    # Cambiar index_alternativa a tabla alternativas donde tipo_respuesta_render in 'radio-button-card', 'multiple-options'
    op.execute("update cpat.alternativas set index_alt = 1 where id_pregunta = 6 and id_alternativa = 161;")
    op.execute("update cpat.alternativas set index_alt = 2 where id_pregunta = 6 and id_alternativa = 162;")
    op.execute("update cpat.alternativas set index_alt = 3 where id_pregunta = 6 and id_alternativa = 163;")

    op.execute("update cpat.alternativas set index_alt = 1 where id_pregunta = 18 and id_alternativa = 64;")
    op.execute("update cpat.alternativas set index_alt = 2 where id_pregunta = 18 and id_alternativa = 65;")
    op.execute("update cpat.alternativas set index_alt = 3 where id_pregunta = 18 and id_alternativa = 63;")

    op.execute("update cpat.alternativas set index_alt = 1 where id_pregunta = 20 and id_alternativa = 74;")
    op.execute("update cpat.alternativas set index_alt = 2 where id_pregunta = 20 and id_alternativa = 75;")
    op.execute("update cpat.alternativas set index_alt = 3 where id_pregunta = 20 and id_alternativa = 76;")

    op.execute("update cpat.alternativas set index_alt = 1 where id_pregunta = 23 and id_alternativa = 83;")
    op.execute("update cpat.alternativas set index_alt = 2 where id_pregunta = 23 and id_alternativa = 84;")
    op.execute("update cpat.alternativas set index_alt = 3 where id_pregunta = 23 and id_alternativa = 85;")
    op.execute("update cpat.alternativas set index_alt = 4 where id_pregunta = 23 and id_alternativa = 86;")
    op.execute("update cpat.alternativas set index_alt = 5 where id_pregunta = 23 and id_alternativa = 87;")
    op.execute("update cpat.alternativas set index_alt = 6 where id_pregunta = 23 and id_alternativa = 88;")

    op.execute("update cpat.alternativas set index_alt = 1 where id_pregunta = 26 and id_alternativa = 94;")
    op.execute("update cpat.alternativas set index_alt = 2 where id_pregunta = 26 and id_alternativa = 95;")
    op.execute("update cpat.alternativas set index_alt = 3 where id_pregunta = 26 and id_alternativa = 96;")
    op.execute("update cpat.alternativas set index_alt = 4 where id_pregunta = 26 and id_alternativa = 97;")

    op.execute("update cpat.alternativas set index_alt = 1 where id_pregunta = 27 and id_alternativa = 98;")
    op.execute("update cpat.alternativas set index_alt = 2 where id_pregunta = 27 and id_alternativa = 99;")
    op.execute("update cpat.alternativas set index_alt = 3 where id_pregunta = 27 and id_alternativa = 100;")
    op.execute("update cpat.alternativas set index_alt = 4 where id_pregunta = 27 and id_alternativa = 101;")

    op.execute("update cpat.alternativas set index_alt = 1 where id_pregunta = 29 and id_alternativa = 164;")
    op.execute("update cpat.alternativas set index_alt = 2 where id_pregunta = 29 and id_alternativa = 165;")

    op.execute("update cpat.alternativas set index_alt = 1 where id_pregunta = 32 and id_alternativa = 181;")
    op.execute("update cpat.alternativas set index_alt = 2 where id_pregunta = 32 and id_alternativa = 182;")

    op.execute("update cpat.alternativas set index_alt = 1 where id_pregunta = 33 and id_alternativa = 117;")
    op.execute("update cpat.alternativas set index_alt = 2 where id_pregunta = 33 and id_alternativa = 118;")
    op.execute("update cpat.alternativas set index_alt = 3 where id_pregunta = 33 and id_alternativa = 119;")
    op.execute("update cpat.alternativas set index_alt = 4 where id_pregunta = 33 and id_alternativa = 120;")

    op.execute("update cpat.alternativas set index_alt = 1 where id_pregunta = 36 and id_alternativa = 128;")
    op.execute("update cpat.alternativas set index_alt = 2 where id_pregunta = 36 and id_alternativa = 129;")
    op.execute("update cpat.alternativas set index_alt = 3 where id_pregunta = 36 and id_alternativa = 130;")

    op.execute("update cpat.alternativas set index_alt = 1 where id_pregunta = 70 and id_alternativa = 159;")
    op.execute("update cpat.alternativas set index_alt = 2 where id_pregunta = 70 and id_alternativa = 160;")

    op.execute("update cpat.alternativas set index_alt = 1 where id_pregunta = 88 and id_alternativa = 210;")
    op.execute("update cpat.alternativas set index_alt = 2 where id_pregunta = 88 and id_alternativa = 211;")

    op.execute("update cpat.alternativas set index_alt = 1 where id_pregunta = 100 and id_alternativa = 241;")
    op.execute("update cpat.alternativas set index_alt = 2 where id_pregunta = 100 and id_alternativa = 242;")
    op.execute("update cpat.alternativas set index_alt = 3 where id_pregunta = 100 and id_alternativa = 243;")
    op.execute("update cpat.alternativas set index_alt = 4 where id_pregunta = 100 and id_alternativa = 244;")
    op.execute("update cpat.alternativas set index_alt = 5 where id_pregunta = 100 and id_alternativa = 245;")

    op.execute("update cpat.alternativas set index_alt = 1 where id_pregunta = 101 and id_alternativa = 246;")
    op.execute("update cpat.alternativas set index_alt = 2 where id_pregunta = 101 and id_alternativa = 247;")
    op.execute("update cpat.alternativas set index_alt = 3 where id_pregunta = 101 and id_alternativa = 248;")
    op.execute("update cpat.alternativas set index_alt = 4 where id_pregunta = 101 and id_alternativa = 249;")
    op.execute("update cpat.alternativas set index_alt = 5 where id_pregunta = 101 and id_alternativa = 250;")

    op.execute("update cpat.alternativas set index_alt = 1 where id_pregunta = 105 and id_alternativa = 256;")
    op.execute("update cpat.alternativas set index_alt = 2 where id_pregunta = 105 and id_alternativa = 257;")


def downgrade() -> None:
    pass
