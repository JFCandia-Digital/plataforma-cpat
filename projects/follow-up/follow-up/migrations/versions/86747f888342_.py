"""empty message

Revision ID: 86747f888342
Revises: f19f5197faac
Create Date: 2026-03-10 17:10:07.508987

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '86747f888342'
down_revision = 'f19f5197faac'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        INSERT INTO plan.plan_catalogs 
        (id, des_table, id_table, cod_table, rel_table, sequence, active, created_at, update_at)
        VALUES 
        ('90996fde-ff68-4902-b69d-178b6b5d3683', 'v_descripcion_no_aplica', 5, 0, 0, 0, true, '2026-03-10 12:19:28', '2026-03-10 12:19:28'),
        ('be45111b-08e0-476a-877c-187f9f9e6d2d', 'Cuando el procedimiento administrativo se realice en una plataforma electrónica provista por otro órgano de la Administración del Estado', 0, 1, 5, 1, true, '2026-03-10 12:19:28', '2026-03-10 12:19:28'),
        ('de107dfd-598f-445a-89a1-5aa225ebb07a', 'Cuando la institución debe reclasificar el tipo de registro identificado como procedimiento administrativo de función específica', 0, 2, 5, 2, true, '2026-03-10 12:19:28', '2026-03-10 12:19:28'),
        ('ce163438-0687-48a1-92ab-3009585722de', 'Cuando por la naturaleza y características del servicio digital no aplique el hito definitivo en la iniciativa', 0, 3, 5, 3, true, '2026-03-10 12:19:28', '2026-03-10 12:19:28'),
        ('1178d9ba-3505-46e0-966c-90a8ef372039', 'Otro motivo', 0, 4, 5, 4, true, '2026-03-10 12:19:28', '2026-03-10 12:19:28'),

        ('5ca4bbc3-ba9e-4fd3-9725-e4edcac06430', 'v_status_actividad', 4, 0, 0, 0, true, '2026-03-10 12:19:28', '2026-03-10 12:19:28'),
        ('ff62765d-4d89-4926-b088-629ec21b3292', 'Finalizada', 0, 1, 4, 1, true, '2026-03-10 12:19:28', '2026-03-10 12:19:28'),
        ('fe028427-50b8-450d-833a-631a1e9bd79b', 'Sin finalizar', 0, 2, 4, 2, true, '2026-03-10 12:19:28', '2026-03-10 12:19:28');
    """)

def downgrade():
    op.execute("""
        DELETE FROM plan.plan_catalogs 
        WHERE id IN (
            '90996fde-ff68-4902-b69d-178b6b5d3683', 'be45111b-08e0-476a-877c-187f9f9e6d2d',
            'de107dfd-598f-445a-89a1-5aa225ebb07a', 'ce163438-0687-48a1-92ab-3009585722de',
            '1178d9ba-3505-46e0-966c-90a8ef372039', '5ca4bbc3-ba9e-4fd3-9725-e4edcac06430',
            'ff62765d-4d89-4926-b088-629ec21b3292', 'fe028427-50b8-450d-833a-631a1e9bd79b'
        )
    """)
