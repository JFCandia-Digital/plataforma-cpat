"""0172_registro de ejecuciones en cpat.tareas_programadas

cpat.tareas_programadas deja de guardar solo el pendiente mensual del
histórico y pasa a tener una fila por cada job programado en RQ. Son 4
tareas: histórico (tarea_programada_historico), nocturna (tarea_nocturna),
cierre de periodo (tarea_cierre_periodo) y notificación de apertura
(tarea_notificacion_apertura). La fila va de Pendiente a En ejecución y de ahí
a Completada o Error, o queda Cancelada si se borra el job antes de correr.
Una fila Pendiente con fecha_limite pasada es una tarea que no se ejecutó.

- Crea la tabla si no existe, con la estructura que tiene en producción. En
  los ambientes desplegados ya existe: se creó a mano, fuera de Alembic.
- Agrega job_id (id del job en RQ, con índice único), fecha_inicio, fecha_fin
  y detalle (mensaje de error).
- La tarea histórico pasa a correr todos los días: las filas Pendiente futuras
  del histórico mensual (sin job_id) quedan Cancelada. Las pendientes pasadas
  no se tocan, porque muestran ejecuciones que no ocurrieron.

No toca historico.f_guardado_historico().

El downgrade quita el índice y las columnas nuevas. No borra la tabla, que en
los ambientes desplegados existía antes de esta migración, ni deshace las
cancelaciones.

Revision ID: 7d2cfd88a018
Revises: 1353bfad7560
Create Date: 2026-12-07 12:00:00.000000

"""

from alembic import op


# revision identifiers, used by Alembic.
revision = "7d2cfd88a018"
down_revision = "1353bfad7560"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS cpat.tareas_programadas (
            id serial PRIMARY KEY,
            nombre_tarea character varying(255) NOT NULL,
            descripcion text,
            fecha_creacion timestamp without time zone,
            fecha_limite timestamp without time zone,
            fecha_actualizacion timestamp without time zone,
            estado character varying(50) DEFAULT 'pendiente'
        );

        ALTER TABLE cpat.tareas_programadas
            ADD COLUMN IF NOT EXISTS job_id character varying(50),
            ADD COLUMN IF NOT EXISTS fecha_inicio timestamp without time zone,
            ADD COLUMN IF NOT EXISTS fecha_fin timestamp without time zone,
            ADD COLUMN IF NOT EXISTS detalle text;

        CREATE UNIQUE INDEX IF NOT EXISTS tareas_programadas_job_id_unq
            ON cpat.tareas_programadas (job_id);

        UPDATE cpat.tareas_programadas
        SET estado = 'Cancelada',
            detalle = 'Reemplazada por la ejecución diaria',
            fecha_actualizacion = now() AT TIME ZONE 'America/Santiago'
        WHERE nombre_tarea = 'tarea_programada_historico'
          AND estado = 'Pendiente'
          AND job_id IS NULL
          AND fecha_limite > now() AT TIME ZONE 'America/Santiago';
        """
    )


def downgrade():
    op.execute(
        """
        DROP INDEX IF EXISTS cpat.tareas_programadas_job_id_unq;

        ALTER TABLE cpat.tareas_programadas
            DROP COLUMN IF EXISTS detalle,
            DROP COLUMN IF EXISTS fecha_fin,
            DROP COLUMN IF EXISTS fecha_inicio,
            DROP COLUMN IF EXISTS job_id;
        """
    )
