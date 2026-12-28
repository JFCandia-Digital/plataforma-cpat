"""archiva f_estadisticas_nomina y f_pa_envia_notificaciones

Mueve dos funciones sin uso (no las llama el backend ni ninguna función, vista o trigger)
al esquema public con el sufijo _res, y las quita de cpat. Se usa ALTER FUNCTION para
conservar el cuerpo, el dueño y los permisos; el downgrade las devuelve tal cual.

En cert y staging las funciones venían del volcado. Alembic no las creaba, así que
una base vacía no las tiene: el upgrade las mueve solo si existen.

Revision ID: adc7de565102
Revises: 6cb858c3e9ca
Create Date: 2026-11-05 17:51:25.690974

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "adc7de565102"
down_revision = "6cb858c3e9ca"
branch_labels = None
depends_on = None


def upgrade():
    # se renombra dentro de cpat y luego se mueve, para no chocar con nombres en public
    op.execute(
        """
        DO $$
        BEGIN
            IF to_regprocedure('cpat.f_estadisticas_nomina(text[])') IS NOT NULL THEN
                ALTER FUNCTION cpat.f_estadisticas_nomina(text[]) RENAME TO f_estadisticas_nomina_res;
                ALTER FUNCTION cpat.f_estadisticas_nomina_res(text[]) SET SCHEMA public;
            END IF;
            IF to_regprocedure('cpat.f_pa_envia_notificaciones(integer, integer, character varying)') IS NOT NULL THEN
                ALTER FUNCTION cpat.f_pa_envia_notificaciones(integer, integer, character varying)
                    RENAME TO f_pa_envia_notificaciones_res;
                ALTER FUNCTION cpat.f_pa_envia_notificaciones_res(integer, integer, character varying)
                    SET SCHEMA public;
            END IF;
        END
        $$;
        """
    )


def downgrade():
    op.execute(
        "ALTER FUNCTION public.f_pa_envia_notificaciones_res(integer, integer, character varying) SET SCHEMA cpat;"
    )
    op.execute(
        "ALTER FUNCTION cpat.f_pa_envia_notificaciones_res(integer, integer, character varying) "
        "RENAME TO f_pa_envia_notificaciones;"
    )
    op.execute("ALTER FUNCTION public.f_estadisticas_nomina_res(text[]) SET SCHEMA cpat;")
    op.execute("ALTER FUNCTION cpat.f_estadisticas_nomina_res(text[]) RENAME TO f_estadisticas_nomina;")
