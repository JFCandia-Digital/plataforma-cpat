"""empty message

Revision ID: 4447933fe3ae
Revises: f9322c4ba1ab
Create Date: 2025-08-13 18:08:48.715066

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '4447933fe3ae'
down_revision = 'f9322c4ba1ab'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'activities_catalogs',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('initiative_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('label', sa.Text(), nullable=True),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('type_id', sa.Integer(), nullable=True),
        sa.Column('sequence', sa.Integer(), nullable=True),
        sa.Column('active', sa.Boolean(), server_default=sa.text('true'), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('update_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name='activities_catalogs_pkey'),
        sa.UniqueConstraint('initiative_id', 'name', name='activities_catalogs_unique'),
        sa.UniqueConstraint('initiative_id', 'label', name='activities_catalogs_unique2'),
        sa.ForeignKeyConstraint(
            ['initiative_id'],
            ['plan.initiatives_catalogs.id'],
            name='activities_catalogs_initiative_id_fkey'
        ),
        schema='plan'
    )

    op.drop_table('activities_milestones', schema='plan')

    op.create_table(
        'activities_milestones',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('initiative_oae_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('activity_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('start_date', sa.TIMESTAMP(), nullable=False),
        sa.Column('end_date', sa.TIMESTAMP(), nullable=False),
        sa.Column('observations', sa.Text(), nullable=False),
        sa.Column('sequence', sa.Integer(), nullable=True),
        sa.Column('active', sa.Boolean(), server_default=sa.text('true'), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('update_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name='activities_milestones_pkey'),
        sa.ForeignKeyConstraint(
            ['initiative_oae_id'],
            ['plan.initiatives_oaes.id'],
            name='activities_milestones_initiative_oae_id_fkey'
        ),
        sa.ForeignKeyConstraint(
            ['activity_id'],
            ['plan.activities_catalogs.id'],
            name='activities_milestones_activities_catalogs_activity_id_fkey'
        ),
        schema='plan'
    )

def downgrade():
    pass