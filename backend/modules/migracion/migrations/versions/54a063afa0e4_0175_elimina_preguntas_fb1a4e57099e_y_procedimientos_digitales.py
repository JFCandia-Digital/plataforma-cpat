"""0175_elimina cpat.preguntas_fb1a4e57099e y cpat.procedimientos_digitales

Ninguna de las dos tablas se lee ni se escribe: no las usa el backend, ni la
API pública, ni el front, ni ninguna función, vista o trigger de la base, y
ninguna FK las apunta.

- cpat.preguntas_fb1a4e57099e es el respaldo de cpat.preguntas que dejó la
  0029 (fb1a4e57099e) antes de cargar preguntas_2.csv. El downgrade de la
  0029 no la borra, así que quedó en todas las bases.
- cpat.procedimientos_digitales no la crea ninguna migración: solo está en
  bases restauradas desde un volcado. Sus FK apuntan a
  cpat.procedimiento_administrativo y a cpat.instituciones; nada la apunta a
  ella.

Ambas se eliminan con IF EXISTS, porque en una base creada con alembic no
existe procedimientos_digitales. No se usa CASCADE: si algún objeto depende
de una de ellas, la migración falla en vez de borrarlo. Las secuencias son
OWNED BY y se van con su tabla; el DROP SEQUENCE IF EXISTS cubre las bases
donde no lo sean.

El downgrade recrea las dos tablas vacías, con sus secuencias, defaults,
claves y FK, con los mismos nombres que en el volcado. No restaura las filas.

Revision ID: 54a063afa0e4
Revises: c312c9fa086b
Create Date: 2026-12-15 11:51:02.000000

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = "54a063afa0e4"
down_revision = "c312c9fa086b"
branch_labels = None
depends_on = None

TABLA_PREGUNTAS_RESPALDO = [
    """
    CREATE TABLE cpat.preguntas_fb1a4e57099e (
        id_pregunta integer NOT NULL,
        pregunta character varying,
        tooltip_descripcion character varying,
        id_tipo_respuesta integer,
        tipo_validacion character varying,
        activo boolean,
        id_pregunta_padre integer,
        seccion character varying,
        etiqueta_pregunta character varying,
        acciones character varying,
        aplicacion character varying,
        fecha_creacion timestamp without time zone,
        fecha_actualizacion timestamp without time zone,
        tipo_respuesta_render character varying,
        secuencia integer,
        CONSTRAINT preguntas_fb1a4e57099e_pkey PRIMARY KEY (id_pregunta)
    )
    """,
    "CREATE SEQUENCE cpat.preguntas_fb1a4e57099e_id_pregunta_seq AS integer "
    "START WITH 1 INCREMENT BY 1 NO MINVALUE NO MAXVALUE CACHE 1",
    "ALTER SEQUENCE cpat.preguntas_fb1a4e57099e_id_pregunta_seq "
    "OWNED BY cpat.preguntas_fb1a4e57099e.id_pregunta",
    "ALTER TABLE ONLY cpat.preguntas_fb1a4e57099e ALTER COLUMN id_pregunta "
    "SET DEFAULT nextval('cpat.preguntas_fb1a4e57099e_id_pregunta_seq'::regclass)",
]

TABLA_PROCEDIMIENTOS_DIGITALES = [
    """
    CREATE TABLE cpat.procedimientos_digitales (
        id bigint NOT NULL,
        id_procedimiento integer NOT NULL,
        id_institucion integer NOT NULL,
        digital boolean,
        CONSTRAINT procedimientos_digitales_pkey PRIMARY KEY (id),
        CONSTRAINT procedimientos_digitales_unique UNIQUE (id_procedimiento, id_institucion),
        CONSTRAINT procedimiento_administrativo_id_institucion_fkey FOREIGN KEY (id_institucion)
            REFERENCES cpat.instituciones(id) ON UPDATE CASCADE ON DELETE CASCADE,
        CONSTRAINT procedimientos_digitales_pa_fkey FOREIGN KEY (id_procedimiento)
            REFERENCES cpat.procedimiento_administrativo(id) ON UPDATE CASCADE ON DELETE CASCADE
    )
    """,
    "CREATE SEQUENCE cpat.procedimientos_digitales_id_seq "
    "START WITH 1 INCREMENT BY 1 NO MINVALUE NO MAXVALUE CACHE 1",
    "ALTER SEQUENCE cpat.procedimientos_digitales_id_seq OWNED BY cpat.procedimientos_digitales.id",
    "ALTER TABLE ONLY cpat.procedimientos_digitales ALTER COLUMN id "
    "SET DEFAULT nextval('cpat.procedimientos_digitales_id_seq'::regclass)",
]


def upgrade():
    op.execute("DROP TABLE IF EXISTS cpat.preguntas_fb1a4e57099e")
    op.execute("DROP SEQUENCE IF EXISTS cpat.preguntas_fb1a4e57099e_id_pregunta_seq")
    op.execute("DROP TABLE IF EXISTS cpat.procedimientos_digitales")
    op.execute("DROP SEQUENCE IF EXISTS cpat.procedimientos_digitales_id_seq")


def downgrade():
    # Solo la estructura: las filas no se restauran
    for sentencia in TABLA_PREGUNTAS_RESPALDO + TABLA_PROCEDIMIENTOS_DIGITALES:
        op.execute(sentencia)
