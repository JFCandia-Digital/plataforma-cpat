"""empty message

Revision ID: 3c6a37f6d6c7
Revises: bde9c1111dcd
Create Date: 2025-09-03 12:25:40.045761

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '3c6a37f6d6c7'
down_revision = 'bde9c1111dcd'
branch_labels = None
depends_on = None


def upgrade():
    op.execute('DROP TABLE IF EXISTS plan.activities_milestones CASCADE;')
    op.execute('DROP TABLE IF EXISTS plan.activities_catalogs CASCADE;')

    op.create_table(
        'activities_catalogs',
        sa.Column('id', sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('initiative_id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('label', sa.Text(), nullable=True),
        sa.Column('parent_id', sa.String(), nullable=True),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('type_id', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('sequence', sa.Integer(), nullable=True),
        sa.Column('active', sa.Boolean(), nullable=True, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('update_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name='activities_catalogs_pkey'),
        sa.UniqueConstraint('initiative_id', 'name', name='activities_catalogs_unique'),
        sa.UniqueConstraint('initiative_id', 'label', name='activities_catalogs_unique2'),
        sa.ForeignKeyConstraint(['initiative_id'], ['plan.initiatives_catalogs.id'], name='activities_catalogs_initiative_id_fkey'),
        schema='plan'
    )

    op.create_table(
        'activities_milestones',
        sa.Column('id', sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('initiative_oae_id', sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('label', sa.Text(), nullable=True),
        sa.Column('parent_id', sa.String(), nullable=True),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('start_date', sa.TIMESTAMP(), nullable=True),
        sa.Column('end_date', sa.TIMESTAMP(), nullable=True),
        sa.Column('observation', sa.Text(), nullable=True),
        sa.Column('sequence', sa.Integer(), nullable=True),
        sa.Column('type_id', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('predefined', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('update_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name='activities_milestones_pkey'),
        sa.ForeignKeyConstraint(['initiative_oae_id'], ['plan.initiatives_oaes.id'], name='activities_milestones_initiative_oae_id_fkey'),
        schema='plan'
    )


def downgrade():
    op.drop_table('activities_milestones', schema='plan')
    op.drop_table('activities_catalogs', schema='plan')