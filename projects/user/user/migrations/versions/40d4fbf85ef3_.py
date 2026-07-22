"""empty message

Revision ID: 40d4fbf85ef3
Revises: af56ae9cf44a
Create Date: 2025-08-05 12:43:05.905037

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '40d4fbf85ef3'
down_revision = 'af56ae9cf44a'
branch_labels = None
depends_on = None


def upgrade():

    op.execute("""
        INSERT INTO public.resource (id, name, active, created_at, update_at)
        VALUES
        ('3fa93a13-0dc3-41e0-a66d-ad83601bd978', 'dimension', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085');
    """)

    op.execute("""
        INSERT INTO public.permission (id, action, resource_id, active, created_at, update_at)
        VALUES
        ('803f520c-da2b-4b16-bc16-25827cfd56f0', 'follow_up-read_all', '3fa93a13-0dc3-41e0-a66d-ad83601bd978', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085'),
        ('3c9741a1-5a50-4e7b-8251-986c94611978', 'follow_up-create', '3fa93a13-0dc3-41e0-a66d-ad83601bd978', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085'),
        ('4991dc74-3dc2-46d7-ba6a-ff706de4e5b5', 'follow_up-read_one', '3fa93a13-0dc3-41e0-a66d-ad83601bd978', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085'),
        ('b609ae79-eac9-4841-91bb-a555a8dfa3d7', 'follow_up-update', '3fa93a13-0dc3-41e0-a66d-ad83601bd978', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085'),
        ('11b6e5e3-8ed8-4705-8eea-82b14f7d93cc', 'follow_up-delete', '3fa93a13-0dc3-41e0-a66d-ad83601bd978', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085');
    """)

    op.execute("""
        INSERT INTO public.roles_permissions (id, role_id, permission_id, active, created_at, update_at)
        VALUES
            ('eb9bcc1e-efb4-445e-afce-583cc62b825f', '29bcfbd0-bb4f-4641-aadf-4830b335f97d', '803f520c-da2b-4b16-bc16-25827cfd56f0', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085'),
            ('5bb2f7b7-c6fc-44ad-a542-1973a3deaa98', '29bcfbd0-bb4f-4641-aadf-4830b335f97d', '3c9741a1-5a50-4e7b-8251-986c94611978', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085'),
            ('cc62f85f-1cb6-43c6-bd9e-cdba4bc7ce8f', '29bcfbd0-bb4f-4641-aadf-4830b335f97d', '4991dc74-3dc2-46d7-ba6a-ff706de4e5b5', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085'),
            ('f3a48b95-1399-4d80-9e56-e55f194e4911', '29bcfbd0-bb4f-4641-aadf-4830b335f97d', 'b609ae79-eac9-4841-91bb-a555a8dfa3d7', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085'),
            ('66c8cb90-8c43-49d6-9400-3c9b3c7ee3f7', '29bcfbd0-bb4f-4641-aadf-4830b335f97d', '11b6e5e3-8ed8-4705-8eea-82b14f7d93cc', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085');
    """)



def downgrade():
    pass