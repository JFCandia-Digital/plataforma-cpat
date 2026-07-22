"""empty message

Revision ID: 7b326d78ae74
Revises: aa6bba2209ae
Create Date: 2025-11-28 10:27:00.577139

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '7b326d78ae74'
down_revision = 'aa6bba2209ae'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        """
        DROP FUNCTION IF EXISTS public.procesar_datos_ejemplo(uuid);
        """
    )
    op.execute(
        """
        DROP FUNCTION IF EXISTS public.procesar_items_y_preguntas(uuid);
        """
    )
    op.execute(
        """
        DROP FUNCTION IF EXISTS plan.test_f_apply_prioritization_dry_run(_oae_id uuid, _data jsonb);
        """
    )
    op.execute(
        """
        DROP FUNCTION IF EXISTS plan.f_get_form_oae(_form_id character varying, _oae_id character varying);
        """
    )


def downgrade():
    pass
