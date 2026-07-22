"""empty message

Revision ID: d3ce03ebe8f5
Revises: 9564a7ee72e3
Create Date: 2025-06-10 15:32:07.750167

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = 'd3ce03ebe8f5'
down_revision = '9564a7ee72e3'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        INSERT INTO public.resource (
            id, "name", active, created_at, update_at
        ) VALUES (
            '01257d6f-c935-45c7-a496-fda757ac9e50',
            'notifications',
            true,
            '2023-12-12 12:44:56.085',
            '2023-12-12 12:44:56.085'
        );
    """)

    op.execute("""
        INSERT INTO public."permission" (
            id, "action", resource_id, active, created_at, update_at
        ) VALUES
            ('c2f8b378-6049-451b-a70a-ad8355ff16a4', 'user-create',   '01257d6f-c935-45c7-a496-fda757ac9e50', true, '2023-12-12 12:51:01.547', '2023-12-12 12:51:01.547'),
            ('754ecabd-0cc1-4777-8cd7-df5e291936b5', 'user-read_one', '01257d6f-c935-45c7-a496-fda757ac9e50', true, '2023-12-12 12:51:20.569', '2023-12-12 12:51:20.569'),
            ('01257d6f-c935-45c7-a496-fda757ac9e50', 'user-read_all', '01257d6f-c935-45c7-a496-fda757ac9e50', true, '2023-12-12 12:51:27.806', '2023-12-12 12:51:27.806'),
            ('534630a8-e2f4-4efb-8a83-eaf9d832ff30', 'user-update',   '01257d6f-c935-45c7-a496-fda757ac9e50', true, '2023-12-12 12:51:33.822', '2023-12-12 12:51:33.822'),
            ('1cab6c63-15b4-4d70-852b-0401d0863093', 'user-delete',   '01257d6f-c935-45c7-a496-fda757ac9e50', true, '2023-07-21 01:09:37.570', '2023-07-21 01:09:37.570');
    """)

    op.execute("""
        INSERT INTO public.roles_permissions (
            id, role_id, permission_id, active, created_at, update_at
        ) VALUES
            ('01257d6f-c935-45c7-a496-fda757ac9e50', '29bcfbd0-bb4f-4641-aadf-4830b335f97d', '01257d6f-c935-45c7-a496-fda757ac9e50', true, '2025-01-09 17:02:44.334', '2025-01-09 17:02:44.334'),
            ('534630a8-e2f4-4efb-8a83-eaf9d832ff30', '29bcfbd0-bb4f-4641-aadf-4830b335f97d', '534630a8-e2f4-4efb-8a83-eaf9d832ff30', true, '2025-01-09 17:02:44.334', '2025-01-09 17:02:44.334'),
            ('640668d0-56cb-47b9-9af7-1c891b427d10', '29bcfbd0-bb4f-4641-aadf-4830b335f97d', '1cab6c63-15b4-4d70-852b-0401d0863093', true, '2025-01-09 17:02:44.334', '2025-01-09 17:02:44.334'),
            ('c2f8b378-6049-451b-a70a-ad8355ff16a4', '29bcfbd0-bb4f-4641-aadf-4830b335f97d', 'c2f8b378-6049-451b-a70a-ad8355ff16a4', true, '2025-01-09 17:02:44.334', '2025-01-09 17:02:44.334'),
            ('754ecabd-0cc1-4777-8cd7-df5e291936b5', '29bcfbd0-bb4f-4641-aadf-4830b335f97d', '754ecabd-0cc1-4777-8cd7-df5e291936b5', true, '2025-01-09 17:02:44.334', '2025-01-09 17:02:44.334');
    """)


def downgrade():
    pass
