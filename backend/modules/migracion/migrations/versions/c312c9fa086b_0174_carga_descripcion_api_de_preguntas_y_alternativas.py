"""0174_carga descripcion_api de preguntas y alternativas

Carga en cpat.preguntas.descripcion_api y en cpat.alternativas.descripcion_api
los textos del diccionario de datos, que son los que muestra
/preguntas-respuestas de la API pública como `descripcion`.

Los textos están en sql_scripts/data/update_20261210/, en dos CSV generados
desde el diccionario (Excel con las hojas preguntas y alternativas):

- preguntas_descripcion_api.csv: id_pregunta y descripcion_api (48 filas).
- alternativas_descripcion_api.csv: id_pregunta, id_alternativa y
  descripcion_api (531 filas).

Además, todas las alternativas con labels = 'texto-libre' quedan con
"Texto ingresado por el usuario". Esto va después de los CSV y manda sobre
ellos.

Los CSV solo traen las filas con texto: una celda vacía del diccionario no
pisa lo que haya en la base. Las preguntas y alternativas que no están en los
CSV no se tocan; por ejemplo, la 16 y la 17 conservan el texto que copió la
0161 desde tooltip_descripcion. Se cargan también las preguntas sin llave_api
y sus alternativas, aunque la API no las publique.

Solo escribe las filas que difieren. Si en un ambiente falta una pregunta o
alternativa, su UPDATE no afecta filas y la migración sigue.

El downgrade vuelve al estado de la 0173 solo en las filas cuyo
descripcion_api sigue siendo el texto cargado (si después se editó a mano, se
mantiene): las preguntas con llave_api vuelven al tooltip, como lo dejó la
0161, y las demás preguntas y las alternativas (también las de texto libre)
vuelven a NULL, como las dejó la 0165.

Revision ID: c312c9fa086b
Revises: 875b93dd9f70
Create Date: 2026-12-10 14:47:38.842564

"""
import os

from alembic import op
import sqlalchemy as sa

from utils import load_data


# revision identifiers, used by Alembic.
revision = "c312c9fa086b"
down_revision = "875b93dd9f70"
branch_labels = None
depends_on = None

DATOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "sql_scripts", "data", "update_20261210")

TEXTO_LIBRE = "Texto ingresado por el usuario"

# Lo que dejó la 0161 en las preguntas con llave_api; las demás quedaron en NULL.
DESCRIPCION_0173 = "CASE WHEN llave_api IS NOT NULL THEN NULLIF(btrim(tooltip_descripcion), '') END"


def _preguntas():
    filas = load_data(os.path.join(DATOS, "preguntas_descripcion_api.csv"))
    return [{"id_pregunta": int(f["id_pregunta"]), "texto": f["descripcion_api"]} for f in filas]


def _alternativas():
    filas = load_data(os.path.join(DATOS, "alternativas_descripcion_api.csv"))
    return [
        {
            "id_pregunta": int(f["id_pregunta"]),
            "id_alternativa": int(f["id_alternativa"]),
            "texto": f["descripcion_api"],
        }
        for f in filas
    ]


def upgrade():
    for fila in _preguntas():
        op.execute(
            sa.text(
                "UPDATE cpat.preguntas SET descripcion_api = :texto "
                "WHERE id_pregunta = :id_pregunta AND descripcion_api IS DISTINCT FROM :texto"
            ).bindparams(**fila)
        )
    for fila in _alternativas():
        op.execute(
            sa.text(
                "UPDATE cpat.alternativas SET descripcion_api = :texto "
                "WHERE id_pregunta = :id_pregunta AND id_alternativa = :id_alternativa "
                "AND descripcion_api IS DISTINCT FROM :texto"
            ).bindparams(**fila)
        )
    op.execute(
        sa.text(
            "UPDATE cpat.alternativas SET descripcion_api = :texto "
            "WHERE labels = 'texto-libre' AND descripcion_api IS DISTINCT FROM :texto"
        ).bindparams(texto=TEXTO_LIBRE)
    )


def downgrade():
    op.execute(
        sa.text(
            "UPDATE cpat.alternativas SET descripcion_api = NULL "
            "WHERE labels = 'texto-libre' AND descripcion_api = :texto"
        ).bindparams(texto=TEXTO_LIBRE)
    )
    for fila in _preguntas():
        op.execute(
            sa.text(
                f"UPDATE cpat.preguntas SET descripcion_api = {DESCRIPCION_0173} "
                "WHERE id_pregunta = :id_pregunta AND descripcion_api = :texto"
            ).bindparams(**fila)
        )
    for fila in _alternativas():
        op.execute(
            sa.text(
                "UPDATE cpat.alternativas SET descripcion_api = NULL "
                "WHERE id_pregunta = :id_pregunta AND id_alternativa = :id_alternativa AND descripcion_api = :texto"
            ).bindparams(**fila)
        )
