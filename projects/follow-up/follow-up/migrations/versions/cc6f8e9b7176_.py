"""empty message

Revision ID: cc6f8e9b7176
Revises: 3c6a37f6d6c7
Create Date: 2025-09-03 12:45:24.629572

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = 'cc6f8e9b7176'
down_revision = '3c6a37f6d6c7'
branch_labels = None
depends_on = None


def upgrade():
    op.drop_constraint(
        'activities_catalogs_unique2',
        'activities_catalogs',
        schema='plan',
        type_='unique'
    )


def downgrade():
    op.create_unique_constraint(
        'activities_catalogs_unique2',
        'activities_catalogs',
        ['initiative_id', 'label'],
        schema='plan'
    )
