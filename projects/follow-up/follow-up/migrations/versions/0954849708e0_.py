"""empty message

Revision ID: 0954849708e0
Revises: b51d8bee9f05
Create Date: 2025-08-12 17:01:36.851634

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '0954849708e0'
down_revision = 'b51d8bee9f05'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'initiatives_catalogs',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('subdimension_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('label', sa.Text(), nullable=True),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('gap', sa.Text(), nullable=True),
        sa.Column('process_indicator', sa.Text(), nullable=True),
        sa.Column('impact_indicator', sa.Text(), nullable=True),
        sa.Column('objetive', sa.Text(), nullable=True),
        sa.Column('active', sa.Boolean(), nullable=True, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('update_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name='initiatives_catalogs_pkey'),
        sa.UniqueConstraint('subdimension_id', 'name', name='initiatives_catalogs_unique'),
        sa.ForeignKeyConstraint(['subdimension_id'], ['plan.subdimensions.id'], name='initiatives_catalogs_subdimension_id_fkey'),
        schema='plan'
    )

    op.create_table(
        'initiatives_oaes',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('subdimension_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('initiative_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('oae_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('responsible_area_id', sa.Text(), nullable=True),
        sa.Column('cost_id', sa.Text(), nullable=True),
        sa.Column('active', sa.Boolean(), nullable=True, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('update_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name='initiatives_oaes_pkey'),
        sa.UniqueConstraint('initiative_id', 'oae_id', name='initiatives_oaes_unique'),
        sa.ForeignKeyConstraint(['oae_id'], ['public.oae.id'], name='initiatives_oaes_oae_id_fkey'),
        sa.ForeignKeyConstraint(['subdimension_id'], ['plan.subdimensions.id'], name='initiatives_oaes_subdimension_id_fkey'),
        sa.ForeignKeyConstraint(['initiative_id'], ['plan.initiatives_catalogs.id'], name='initiatives_oaes_initiatives_catalogs_id_fkey'),
        schema='plan'
    )

    op.create_table(
        'activities_milestones',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('initiative_oae_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('type_id', sa.Integer(), nullable=True),
        sa.Column('label', sa.Text(), nullable=True),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('start_date', sa.TIMESTAMP(), nullable=False),
        sa.Column('end_date', sa.TIMESTAMP(), nullable=False),
        sa.Column('observations', sa.Text(), nullable=False),
        sa.Column('sequence', sa.Integer(), nullable=True),
        sa.Column('active', sa.Boolean(), nullable=True, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('update_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name='activities_milestones_pkey'),
        sa.UniqueConstraint('label', name='activities_milestones_unique'),
        sa.ForeignKeyConstraint(['initiative_oae_id'], ['plan.initiatives_oaes.id'], name='activities_milestones_initiative_oae_id_fkey'),
        schema='plan'
    )

    op.create_table(
        'plan_catalogs',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('des_table', sa.String(length=150), nullable=False),
        sa.Column('id_table', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('cod_table', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('rel_table', sa.Integer(), nullable=False, server_default=sa.text('0')),
        sa.Column('sequence', sa.Integer(), nullable=True),
        sa.Column('active', sa.Boolean(), nullable=True, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('update_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name='plan_catalogs_pkey'),
        sa.UniqueConstraint('des_table', 'cod_table', 'rel_table', name='plan_catalogs_unique_1'),
        schema='plan'
    )


def downgrade():
    op.drop_table('plan_catalogs', schema='plan')
    op.drop_table('activities_milestones', schema='plan')
    op.drop_table('initiatives_oaes', schema='plan')
    op.drop_table('initiatives_catalogs', schema='plan')

