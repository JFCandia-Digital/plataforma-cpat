"""columnas y tablas que cert ya tiene

El código lee estas columnas y tablas, y el esquema de cert ya las tiene.
Alembic no las creaba, así que una base vacía quedaba corta. Upgrade es
idempotente: en cert los objetos ya existen y no se vuelven a crear.

No se crean cpat.brechasinstituciones ni public.codigos: ningún módulo las lee.
La primera repite las columnas de brechas_instituciones. La segunda solo
aparece en una función del volcado, no en el código.

Revision ID: c4e8a1b27f30
Revises: a3c7e91f5b2d
Create Date: 2026-11-03 03:20:00.000000

"""

from alembic import op


revision = "c4e8a1b27f30"
down_revision = "a3c7e91f5b2d"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Estructura tomada de cpat-20260721-schema.sql, sin filas.
    op.execute(
        """
        ALTER TABLE cpat.periodos
            ADD COLUMN IF NOT EXISTS nivel_notificacion bigint DEFAULT 2;
        ALTER TABLE cpat.periodos
            ADD COLUMN IF NOT EXISTS tarea_id_apertura character varying(50);
        ALTER TABLE cpat.periodos
            ADD COLUMN IF NOT EXISTS tarea_id_cierre character varying(50);

        CREATE TABLE IF NOT EXISTS cpat.brechas_instituciones (
            id bigint NOT NULL,
            id_periodo integer NOT NULL,
            id_institucion integer NOT NULL,
            metadata jsonb,
            fecha_creacion timestamp without time zone NOT NULL,
            fecha_actualizacion timestamp without time zone NOT NULL
        );
        CREATE SEQUENCE IF NOT EXISTS cpat.brechas_instituciones_id_seq;
        ALTER SEQUENCE cpat.brechas_instituciones_id_seq OWNED BY cpat.brechas_instituciones.id;
        ALTER TABLE cpat.brechas_instituciones
            ALTER COLUMN id SET DEFAULT nextval('cpat.brechas_instituciones_id_seq');

        CREATE TABLE IF NOT EXISTS cpat.brechas_recomendaciones (
            id bigint NOT NULL,
            label character varying NOT NULL,
            estandar text NOT NULL,
            recomendacion text NOT NULL,
            fecha_creacion timestamp without time zone NOT NULL,
            fecha_actualizacion timestamp without time zone NOT NULL
        );
        CREATE SEQUENCE IF NOT EXISTS cpat.brechas_recomendaciones_id_seq;
        ALTER SEQUENCE cpat.brechas_recomendaciones_id_seq OWNED BY cpat.brechas_recomendaciones.id;
        ALTER TABLE cpat.brechas_recomendaciones
            ALTER COLUMN id SET DEFAULT nextval('cpat.brechas_recomendaciones_id_seq');

        CREATE TABLE IF NOT EXISTS cpat.tmp_procedimientos_integraciones (
            id_pa_cpat character varying NOT NULL,
            etapa character varying NOT NULL,
            anio integer NOT NULL,
            cantidad_trx integer,
            activo boolean
        );

        CREATE SCHEMA IF NOT EXISTS historico;
        CREATE TABLE IF NOT EXISTS historico.historicos_procedimientos (
            id bigint NOT NULL,
            mes integer NOT NULL,
            anio integer NOT NULL,
            id_institucion integer NOT NULL,
            id_procedimiento integer NOT NULL,
            nomina jsonb,
            pago jsonb,
            marco_normativo jsonb,
            interop jsonb,
            fecha_creacion timestamp without time zone NOT NULL,
            fecha_actualizacion timestamp without time zone NOT NULL
        );
        CREATE SEQUENCE IF NOT EXISTS historico.historicos_procedimientos_id_seq;
        ALTER SEQUENCE historico.historicos_procedimientos_id_seq
            OWNED BY historico.historicos_procedimientos.id;
        ALTER TABLE historico.historicos_procedimientos
            ALTER COLUMN id SET DEFAULT nextval('historico.historicos_procedimientos_id_seq');
        """
    )
    _constraint(
        "brechas_institciones_pkey",
        "ALTER TABLE cpat.brechas_instituciones ADD CONSTRAINT brechas_institciones_pkey PRIMARY KEY (id)",
    )
    _constraint(
        "brechas_institciones_unq",
        "ALTER TABLE cpat.brechas_instituciones "
        "ADD CONSTRAINT brechas_institciones_unq UNIQUE (id_periodo, id_institucion)",
    )
    _constraint(
        "brechas_institciones_instituciones_fkey",
        "ALTER TABLE cpat.brechas_instituciones ADD CONSTRAINT brechas_institciones_instituciones_fkey "
        "FOREIGN KEY (id_institucion) REFERENCES cpat.instituciones(id) ON UPDATE CASCADE ON DELETE CASCADE",
    )
    _constraint(
        "brechas_institciones_periodos_fkey",
        "ALTER TABLE cpat.brechas_instituciones ADD CONSTRAINT brechas_institciones_periodos_fkey "
        "FOREIGN KEY (id_periodo) REFERENCES cpat.periodos(id) ON UPDATE CASCADE ON DELETE CASCADE",
    )
    _constraint(
        "brechas_recomendaciones_pkey",
        "ALTER TABLE cpat.brechas_recomendaciones ADD CONSTRAINT brechas_recomendaciones_pkey PRIMARY KEY (id)",
    )
    _constraint(
        "brechas_recomendaciones_unq",
        "ALTER TABLE cpat.brechas_recomendaciones ADD CONSTRAINT brechas_recomendaciones_unq UNIQUE (label)",
    )
    _constraint(
        "historicos_procedimientos_pkey",
        "ALTER TABLE historico.historicos_procedimientos "
        "ADD CONSTRAINT historicos_procedimientos_pkey PRIMARY KEY (id)",
    )
    _constraint(
        "historicos_procedimientos_unq",
        "ALTER TABLE historico.historicos_procedimientos "
        "ADD CONSTRAINT historicos_procedimientos_unq UNIQUE (mes, anio, id_procedimiento)",
    )


def downgrade() -> None:
    # En cert estas tablas ya tenían datos. Este downgrade las borra.
    op.execute(
        """
        ALTER TABLE historico.historicos_procedimientos
            DROP CONSTRAINT IF EXISTS historicos_procedimientos_unq;
        ALTER TABLE historico.historicos_procedimientos
            DROP CONSTRAINT IF EXISTS historicos_procedimientos_pkey;
        DROP TABLE IF EXISTS historico.historicos_procedimientos;
        DROP SEQUENCE IF EXISTS historico.historicos_procedimientos_id_seq;

        DROP TABLE IF EXISTS cpat.tmp_procedimientos_integraciones;

        ALTER TABLE cpat.brechas_recomendaciones DROP CONSTRAINT IF EXISTS brechas_recomendaciones_unq;
        ALTER TABLE cpat.brechas_recomendaciones DROP CONSTRAINT IF EXISTS brechas_recomendaciones_pkey;
        DROP TABLE IF EXISTS cpat.brechas_recomendaciones;
        DROP SEQUENCE IF EXISTS cpat.brechas_recomendaciones_id_seq;

        ALTER TABLE cpat.brechas_instituciones DROP CONSTRAINT IF EXISTS brechas_institciones_periodos_fkey;
        ALTER TABLE cpat.brechas_instituciones DROP CONSTRAINT IF EXISTS brechas_institciones_instituciones_fkey;
        ALTER TABLE cpat.brechas_instituciones DROP CONSTRAINT IF EXISTS brechas_institciones_unq;
        ALTER TABLE cpat.brechas_instituciones DROP CONSTRAINT IF EXISTS brechas_institciones_pkey;
        DROP TABLE IF EXISTS cpat.brechas_instituciones;
        DROP SEQUENCE IF EXISTS cpat.brechas_instituciones_id_seq;

        ALTER TABLE cpat.periodos DROP COLUMN IF EXISTS tarea_id_cierre;
        ALTER TABLE cpat.periodos DROP COLUMN IF EXISTS tarea_id_apertura;
        ALTER TABLE cpat.periodos DROP COLUMN IF EXISTS nivel_notificacion;
        """
    )


def _constraint(nombre: str, sentencia: str) -> None:
    op.execute(
        f"""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = '{nombre}') THEN
                {sentencia};
            END IF;
        END
        $$;
        """
    )
