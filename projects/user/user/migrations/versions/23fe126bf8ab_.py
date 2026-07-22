"""empty message

Revision ID: 23fe126bf8ab
Revises: 1c370d32beb4
Create Date: 2025-10-09 13:13:30.732228

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '23fe126bf8ab'
down_revision = '1c370d32beb4'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        UPDATE public.menu
        SET route='backoffice-plan' 
        WHERE route='backoffice-resultados';

        UPDATE public.menu
        SET route='backoffice-plan-diagnostico' 
        WHERE route='backoffice-resultados-diagnostico';

        UPDATE public.menu
        SET route='backoffice-plan-definicion' 
        WHERE route='backoffice-resultados-definicion';

        UPDATE public.menu
        SET route='backoffice-plan-aprobacion' 
        WHERE route='backoffice-resultados-aprobacion';

        UPDATE public.menu
        SET route='backoffice-plan-validacion' 
        WHERE route='backoffice-resultados-validacion';
    """)


def downgrade():
    op.execute("""
        UPDATE public.menu
        SET route='backoffice-resultados' 
        WHERE route='backoffice-plan';

        UPDATE public.menu
        SET route='backoffice-resultados-diagnostico' 
        WHERE route='backoffice-plan-diagnostico';

        UPDATE public.menu
        SET route='backoffice-resultados-definicion' 
        WHERE route='backoffice-plan-definicion';

        UPDATE public.menu
        SET route='backoffice-resultados-aprobacion' 
        WHERE route='backoffice-plan-aprobacion';

        UPDATE public.menu
        SET route='backoffice-resultados-validacion' 
        WHERE route='backoffice-plan-validacion';
    """)
