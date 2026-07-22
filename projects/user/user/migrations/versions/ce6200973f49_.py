"""empty message

Revision ID: ce6200973f49
Revises: 40d4fbf85ef3
Create Date: 2025-08-07 16:42:17.042524

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = 'ce6200973f49'
down_revision = '40d4fbf85ef3'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        UPDATE public.resource
        SET "name" = 'plan'
        WHERE id = '3fa93a13-0dc3-41e0-a66d-ad83601bd978';
    """)

    op.execute("""
        INSERT INTO public.menu (
            id, route, resource_id, roles, active, created_at, update_at, deleted_at
        ) VALUES (
            36,
            'backoffice-plan',
            '3fa93a13-0dc3-41e0-a66d-ad83601bd978'::uuid,
            '{"rol": ["admin_institucional", "usuario_institucional", "invitado_general", "invitado_ministerial", "invitado_institucional"]}'::jsonb,
            true,
            '2024-05-29 14:45:46.000',
            '2024-05-29 14:45:46.000',
            NULL
        );
    """)

    op.execute("""
        INSERT INTO public.roles_permissions (id, role_id, permission_id, active, created_at, update_at, deleted_at) VALUES
        ('53c057aa-b913-4665-be0d-31bfce597476', 'b81f34b4-f4ad-45a7-95ed-3a8c67dac786', '803f520c-da2b-4b16-bc16-25827cfd56f0', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085', NULL),
        ('0bb281a3-0ebd-404f-b712-5395336fd47b', 'b81f34b4-f4ad-45a7-95ed-3a8c67dac786', '3c9741a1-5a50-4e7b-8251-986c94611978', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085', NULL),
        ('48188c53-3410-4c69-8d05-77c98997c38d', 'b81f34b4-f4ad-45a7-95ed-3a8c67dac786', '4991dc74-3dc2-46d7-ba6a-ff706de4e5b5', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085', NULL),
        ('ac3e89d3-1297-4569-aeca-fda9555b7aa3', 'b81f34b4-f4ad-45a7-95ed-3a8c67dac786', 'b609ae79-eac9-4841-91bb-a555a8dfa3d7', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085', NULL),
        ('8f6db8e4-865c-4846-b47f-88dd391ee78f', 'b81f34b4-f4ad-45a7-95ed-3a8c67dac786', '11b6e5e3-8ed8-4705-8eea-82b14f7d93cc', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085', NULL),
        ('dcece4a6-3417-4f65-bafb-e12065bdc5cf', '3b471d26-1eb1-417f-98ad-f2351fe906ce', '803f520c-da2b-4b16-bc16-25827cfd56f0', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085', NULL),
        ('ccfea6a5-9ded-486d-ab74-05173340dad9', '3b471d26-1eb1-417f-98ad-f2351fe906ce', '3c9741a1-5a50-4e7b-8251-986c94611978', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085', NULL),
        ('a0cab07d-9327-4e8e-83bc-a0de3759b959', '3b471d26-1eb1-417f-98ad-f2351fe906ce', '4991dc74-3dc2-46d7-ba6a-ff706de4e5b5', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085', NULL),
        ('8f4eea2a-a962-4bd7-b553-63102931d05c', '3b471d26-1eb1-417f-98ad-f2351fe906ce', 'b609ae79-eac9-4841-91bb-a555a8dfa3d7', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085', NULL),
        ('6de770a5-ce2a-41c0-b64f-b6c258a75e7a', '3b471d26-1eb1-417f-98ad-f2351fe906ce', '11b6e5e3-8ed8-4705-8eea-82b14f7d93cc', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085', NULL),
        ('5a97e5b7-8438-47b5-9be5-d1f7523d91f6', '4223eaf6-5a2b-4a42-b478-604603f684dc', '4991dc74-3dc2-46d7-ba6a-ff706de4e5b5', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085', NULL),
        ('566c9868-af8a-4fa1-bf02-a2305f28592c', '4223eaf6-5a2b-4a42-b478-604603f684dc', '803f520c-da2b-4b16-bc16-25827cfd56f0', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085', NULL),
        ('dc697a95-735f-42db-b4a0-2796e9e79d04', '75f50a38-6745-4892-835a-789a084c0294', '4991dc74-3dc2-46d7-ba6a-ff706de4e5b5', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085', NULL),
        ('b182b7fe-0704-4389-8745-17a4a9f74e84', '75f50a38-6745-4892-835a-789a084c0294', '803f520c-da2b-4b16-bc16-25827cfd56f0', true, '2025-08-05 12:44:56.085', '2025-08-05 12:44:56.085', NULL);
    """)

def downgrade():
    pass
