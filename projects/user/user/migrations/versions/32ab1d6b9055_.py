"""empty message

Revision ID: 32ab1d6b9055
Revises: 02149f92e9a9
Create Date: 2026-01-07 15:39:43.868609

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '32ab1d6b9055'
down_revision = '02149f92e9a9'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        INSERT INTO public.resource
        (id, "name", active, created_at, update_at, deleted_at)
        VALUES('624ab264-6ad3-4774-b5c9-f28aa6e65a40'::uuid, 'report', true, '2025-01-07 01:09:31.428', '2025-01-07 01:09:31.428', NULL);

        INSERT INTO public."permission"
        (id, "action", resource_id, active, created_at, update_at, deleted_at)
        VALUES('d86a0c3e-3640-4235-a04f-0da109ef032d'::uuid, 'report-read_all', '624ab264-6ad3-4774-b5c9-f28aa6e65a40'::uuid, true, '2023-12-12 12:52:48.418', '2023-12-12 12:52:48.418', NULL);

        INSERT INTO public."permission"
        (id, "action", resource_id, active, created_at, update_at, deleted_at)
        VALUES('9b89ca57-3d41-480e-afc9-8605c309e6ca'::uuid, 'report-report_download', '624ab264-6ad3-4774-b5c9-f28aa6e65a40'::uuid, true, '2023-12-12 12:52:48.418', '2023-12-12 12:52:48.418', NULL);


        INSERT INTO public.roles_permissions
        (id, role_id, permission_id, active, created_at, update_at, deleted_at)
        VALUES('1311b71d-f53e-4276-a61b-74a681fec52a'::uuid, '29bcfbd0-bb4f-4641-aadf-4830b335f97d'::uuid, 'd86a0c3e-3640-4235-a04f-0da109ef032d'::uuid, true, '2025-01-09 17:02:44.334', '2025-01-09 17:02:44.334', NULL);

        INSERT INTO public.roles_permissions
        (id, role_id, permission_id, active, created_at, update_at, deleted_at)
        VALUES('69ee60fa-8950-4e39-89d6-188c8ca330c9'::uuid, '29bcfbd0-bb4f-4641-aadf-4830b335f97d'::uuid, '9b89ca57-3d41-480e-afc9-8605c309e6ca'::uuid, true, '2025-01-09 17:02:44.334', '2025-01-09 17:02:44.334', NULL);

        INSERT INTO public.menu
        (id, route, resource_id, roles, active, created_at, update_at, deleted_at)
        VALUES(43, 'admin-reportes', '624ab264-6ad3-4774-b5c9-f28aa6e65a40'::uuid, '{"rol": ["admin_agenda", "super_admin"]}'::jsonb, true, '2024-05-29 14:45:46.000', '2024-05-29 14:45:46.000', NULL);
    """)


def downgrade():
    op.execute("""
        DELETE FROM public.menu
        WHERE id = 43;
    """)
    
    op.execute("""
        DELETE FROM public.roles_permissions
        WHERE id IN (
            '1311b71d-f53e-4276-a61b-74a681fec52a'::uuid,
            '69ee60fa-8950-4e39-89d6-188c8ca330c9'::uuid
        );
    """)

    op.execute("""
        DELETE FROM public.permission
        WHERE id IN (
            'd86a0c3e-3640-4235-a04f-0da109ef032d'::uuid,
            '9b89ca57-3d41-480e-afc9-8605c309e6ca'::uuid
        );
    """)

    op.execute("""
        DELETE FROM public.resource
        WHERE id = '624ab264-6ad3-4774-b5c9-f28aa6e65a40'::uuid;
    """)

