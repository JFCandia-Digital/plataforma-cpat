"""empty message

Revision ID: 2c168d5a4f0b
Revises: df96aa4c8be5
Create Date: 2025-06-13 18:22:38.551985

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '2c168d5a4f0b'
down_revision = 'df96aa4c8be5'
branch_labels = None
depends_on = None


def upgrade():
    op.create_unique_constraint(
        constraint_name='users_oaes_roles_unique',
        table_name='users_oaes_roles',
        columns=['user_id', 'role_id', 'oae_id']
    )


def downgrade():
    pass
