"""empty message

Revision ID: 854c1898755f
Revises: f757d33fe54a
Create Date: 2026-06-16 15:56:18.117080

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '854c1898755f'
down_revision = 'f757d33fe54a'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" INSERT INTO plan.plan_catalogs
                (id, des_table, id_table, cod_table, rel_table, "sequence", active, created_at, update_at, deleted_at)
                VALUES('2e65798a-2502-48f9-b7d7-f1285f184630'::uuid, 'v_descripcion_pospuestos', 6, 0, 0, 0, true, '2026-06-16 12:19:28.000', '2026-06-16 12:19:28.000', NULL);
                """)
    op.execute(""" INSERT INTO plan.plan_catalogs
                (id, des_table, id_table, cod_table, rel_table, "sequence", active, created_at, update_at, deleted_at)
                VALUES('4dc84f1a-fb09-4126-af9c-9c40e5ee5643'::uuid, 'Reducciones presupuestarias externas al servicio que afecten directamente el cumplimiento de los hitos comprometidos para el año en curso', 0, 1, 6, 1, true, '2026-06-16 12:19:28.000', '2026-06-16 12:19:28.000', NULL);
                """)
    op.execute(""" INSERT INTO plan.plan_catalogs
                (id, des_table, id_table, cod_table, rel_table, "sequence", active, created_at, update_at, deleted_at)
                VALUES('8d28bae6-e7f9-44e3-8b8e-3c50f3b640df'::uuid, 'Redefinición de prioridades institucionales por parte de la autoridad, que impacten los plazos de implementación de los hitos durante el año en curso', 0, 2, 6, 2, true, '2026-06-16 12:19:28.000', '2026-06-16 12:19:28.000', NULL);
                """)
    op.execute(""" INSERT INTO plan.plan_catalogs
                (id, des_table, id_table, cod_table, rel_table, "sequence", active, created_at, update_at, deleted_at)
                VALUES('5527319c-9430-46e1-ae21-e79da5d07d5d'::uuid, 'Reestructuración de las áreas involucradas en la implementación de los hitos, entendida como cambios en la estructura organización y/o redistribución del personal', 0, 3, 6, 3, true, '2026-06-16 12:19:28.000', '2026-06-16 12:19:28.000', NULL);
                """)
    
def downgrade():
    op.execute("""
            DELETE FROM plan.plan_catalogs 
            WHERE id IN (
                '2e65798a-2502-48f9-b7d7-f1285f184630'::uuid,
                '4dc84f1a-fb09-4126-af9c-9c40e5ee5643'::uuid,
                '8d28bae6-e7f9-44e3-8b8e-3c50f3b640df'::uuid,
                '5527319c-9430-46e1-ae21-e79da5d07d5d'::uuid
            );
        """)