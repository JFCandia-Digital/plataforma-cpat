"""empty message

Revision ID: 5e5ddb8067c8
Revises: 12a66f96bcdd
Create Date: 2025-05-29 12:58:34.537511

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '5e5ddb8067c8'
down_revision = '12a66f96bcdd'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        INSERT INTO public.menu
        (id, route, resource_id, roles, active, created_at, update_at, deleted_at)
        VALUES
        (1,  'admin',                              'c0e2d171-25d8-44e1-93f5-5e0eac9de9a1', '{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (2,  'admin-estructura',                   'c0e2d171-25d8-44e1-93f5-5e0eac9de9a1', '{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (3,  'admin-estructura-agenda',            'c0e2d171-25d8-44e1-93f5-5e0eac9de9a1', '{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (4,  'admin-estructura-agenda-id',         'c0e2d171-25d8-44e1-93f5-5e0eac9de9a1', '{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (5,  'admin-estructura-eje',               '4a7edcc7-214f-4b01-ba4e-c8580c78a26b', '{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (6,  'admin-estructura-eje-id',            '4a7edcc7-214f-4b01-ba4e-c8580c78a26b', '{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (7,  'admin-estructura-meta',              'a1c5f752-2d75-4c33-bf78-b57fef3ade18','{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (8,  'admin-estructura-meta-id',           'a1c5f752-2d75-4c33-bf78-b57fef3ade18','{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (9,  'admin-estructura-etapa',             '86a07f3c-951a-429c-8c0c-71424e84eb92','{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (10, 'admin-estructura-etapa-id',          '86a07f3c-951a-429c-8c0c-71424e84eb92','{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (11, 'admin-estructura-formulario',        '85de4fc4-470c-4fb6-b0f0-0be835eb2faf','{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (12, 'admin-estructura-formulario-id',     '85de4fc4-470c-4fb6-b0f0-0be835eb2faf','{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (13, 'admin-estructura-formulario-editar-id','85de4fc4-470c-4fb6-b0f0-0be835eb2faf','{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (14, 'admin-estructura-formulario-preview-id','85de4fc4-470c-4fb6-b0f0-0be835eb2faf','{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (15, 'admin-gestion',                      '3ab8b720-42f4-4c90-9ed8-ba15a774f9a0','{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (16, 'admin-gestion-periodo',              '3ab8b720-42f4-4c90-9ed8-ba15a774f9a0','{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (17, 'admin-gestion-periodo-id',           '3ab8b720-42f4-4c90-9ed8-ba15a774f9a0','{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (18, 'admin-avances',                      '3ab8b720-42f4-4c90-9ed8-ba15a774f9a0','{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (19, 'admin-avances-progreso',             '3ab8b720-42f4-4c90-9ed8-ba15a774f9a0','{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (20, 'admin-equipo',                       '42e875c0-ee32-4d1a-8644-22d7fc190e0e','{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (21, 'admin-equipo-usuarios',              '42e875c0-ee32-4d1a-8644-22d7fc190e0e','{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (22, 'admin-equipo-usuarios-id',           '42e875c0-ee32-4d1a-8644-22d7fc190e0e','{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (23, 'admin-equipo-grupos',                '68bd1edd-59d1-49ac-8cff-007f630bddc0','{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (24, 'admin-equipo-grupos-id',             '68bd1edd-59d1-49ac-8cff-007f630bddc0','{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (25, 'admin-equipo-instituciones',         '6ed79438-b800-42fa-8463-85195bffcfde','{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (26, 'admin-equipo-instituciones-id',      '6ed79438-b800-42fa-8463-85195bffcfde','{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (27, 'admin-equipo-roles',                 '240b4614-0f69-412a-af0d-37d286146f81','{"rol": ["admin_agenda","super_admin"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (28, 'backoffice',                         '8654e573-ed0e-4f49-bca7-0417ef3db173','{"rol": ["admin_institucional","usuario_institucional"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (29, 'backoffice-institucion',             '6ed79438-b800-42fa-8463-85195bffcfde','{"rol": ["admin_institucional","usuario_institucional"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (30, 'backoffice-equipo',                  '42e875c0-ee32-4d1a-8644-22d7fc190e0e','{"rol": ["admin_institucional","usuario_institucional"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (31, 'backoffice-declarar',                '8654e573-ed0e-4f49-bca7-0417ef3db173','{"rol": ["admin_institucional","usuario_institucional"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL),
        (32, 'backoffice-declarar-id',             '8654e573-ed0e-4f49-bca7-0417ef3db173','{"rol": ["admin_institucional","usuario_institucional"]}', true, '2024-05-29 14:45:46','2024-05-29 14:45:46', NULL);
    """)


def downgrade():
    op.execute("""
        DELETE FROM public.menu
        WHERE id BETWEEN 1 AND 32;
    """)
