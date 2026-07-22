"""empty message

Revision ID: 284e7412ddc6
Revises: 858228ef09d7
Create Date: 2025-07-09 09:38:58.051047

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '284e7412ddc6'
down_revision = '858228ef09d7'
branch_labels = None
depends_on = None


def upgrade():
    # Actualizaciones de roles en menú
    op.execute("""
        UPDATE public.menu 
        SET roles='{"rol": ["admin_institucional", "usuario_institucional", "invitado_general", "invitado_ministerial", "invitado_institucional"]}'::jsonb 
        WHERE id IN (28, 29, 30, 31);
    """)
    op.execute("""
        UPDATE public.menu
        SET roles='{"rol": ["admin_institucional", "usuario_institucional"]}'::jsonb
        WHERE id=32;
    """)

    # Inserción en menu
    op.execute("""
        INSERT INTO public.menu
        (id, route, resource_id, roles, active, created_at, update_at, deleted_at)
        VALUES(35, 'backoffice-declarar-oae-oae_id-id', '8654e573-ed0e-4f49-bca7-0417ef3db173'::uuid, '{"rol": ["invitado_general", "invitado_ministerial", "invitado_institucional", "super_admin", "admin_agenda"]}'::jsonb, true, '2024-05-29 14:45:46.000', '2024-05-29 14:45:46.000', NULL);
    """)

    # Insertar rol "Invitado general"
    op.execute("""
        INSERT INTO public."role"
        (id, "displayName", "name", active, created_at, update_at, deleted_at, "limit", "scope")
        VALUES('4223eaf6-5a2b-4a42-b478-604603f684dc', 'Invitado general', 'invitado_general', false, '2025-07-08 20:00:40.534', '2025-07-08 20:00:40.534', NULL, NULL, 'three');
    """)

    # Permisos para "Invitado general"
    permisos_general = [
        '4a7d4873-a117-43a9-b35a-b3f3c5a128da', '1c6fa22e-a9ab-4734-bfe2-82b3b7944b74',
        '9c10ba1e-88c9-4555-ae47-4125e81a8c85', '05f1153e-031b-4f33-b1b6-e2c780529a5f',
        'fc89dcd9-2cb1-46d4-b5ad-cc285b27e0ad', '0391b942-420f-4ec7-8c1f-8b7bf74e71b1',
        '8d5937ba-357b-4c61-bc6e-b3f07e3301cc', 'dde8b26f-2568-4165-ae85-67af8a966b3a',
        'a7472d8a-75b3-4178-b5cf-811794255c7c', '2c10f294-5181-4d24-ae9a-add1521d6111',
        '674d9b9f-9636-4588-9866-3247f4303f33', '03df8ff6-40e3-429a-985e-d3f1a2c6bcd5',
        '5ddc0a6a-4003-4d9b-92f7-9b3205b08342'
    ]
    for i, perm_id in enumerate(permisos_general):
        op.execute(f"""
            INSERT INTO public.roles_permissions
            (id, role_id, permission_id, active, created_at, update_at, deleted_at)
            VALUES(gen_random_uuid(), '4223eaf6-5a2b-4a42-b478-604603f684dc', '{perm_id}', true, '2025-07-08 20:53:14.107', '2025-07-08 20:53:14.107', NULL);
        """)

    # Insertar rol "Invitado ministerial"
    op.execute("""
        INSERT INTO public."role"
        (id, "displayName", "name", active, created_at, update_at, deleted_at, "limit", "scope")
        VALUES('75f50a38-6745-4892-835a-789a084c0294', 'Invitado ministerial', 'invitado_ministerial', false, '2025-07-08 20:01:12.109', '2025-07-08 20:01:12.109', NULL, NULL, 'two');
    """)

    # Permisos para "Invitado ministerial"
    permisos_ministerial = [
        'fc89dcd9-2cb1-46d4-b5ad-cc285b27e0ad', '1c6fa22e-a9ab-4734-bfe2-82b3b7944b74',
        '0391b942-420f-4ec7-8c1f-8b7bf74e71b1', '05f1153e-031b-4f33-b1b6-e2c780529a5f',
        'dde8b26f-2568-4165-ae85-67af8a966b3a', 'a7472d8a-75b3-4178-b5cf-811794255c7c',
        '4a7d4873-a117-43a9-b35a-b3f3c5a128da', '2c10f294-5181-4d24-ae9a-add1521d6111',
        '9c10ba1e-88c9-4555-ae47-4125e81a8c85', '8d5937ba-357b-4c61-bc6e-b3f07e3301cc',
        '674d9b9f-9636-4588-9866-3247f4303f33', '03df8ff6-40e3-429a-985e-d3f1a2c6bcd5',
        '5ddc0a6a-4003-4d9b-92f7-9b3205b08342'
    ]
    for i, perm_id in enumerate(permisos_ministerial):
        op.execute(f"""
            INSERT INTO public.roles_permissions
            (id, role_id, permission_id, active, created_at, update_at, deleted_at)
            VALUES(gen_random_uuid(), '75f50a38-6745-4892-835a-789a084c0294', '{perm_id}', true, '2025-07-09 00:10:33.079', '2025-07-09 00:10:33.079', NULL);
        """)


def downgrade():
    pass
