"""empty message

Revision ID: 2b3b2f369d91
Revises: 401bc6a8b69d
Create Date: 2025-08-27 10:40:56.751822

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '2b3b2f369d91'
down_revision = '401bc6a8b69d'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("DROP TABLE IF EXISTS plan.activities_milestones;")
    op.execute("DROP TABLE IF EXISTS plan.initiatives_oaes;")

    op.create_table(
        'initiatives_oaes',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('subdimension_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('oae_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('initiative_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('label', sa.Text(), nullable=True),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('gap', sa.Text(), nullable=True),
        sa.Column('objetive', sa.Text(), nullable=True),
        sa.Column('responsible_area_id', sa.Text(), nullable=True),
        sa.Column('cost_id', sa.Text(), nullable=True),
        sa.Column('process_indicator', sa.Text(), nullable=True),
        sa.Column('impact_indicator', sa.Text(), nullable=True),
        sa.Column('evaltic_code', sa.Text(), nullable=True),
        sa.Column('observation', sa.Text(), nullable=True),
        sa.Column('active', sa.Boolean(), nullable=True, server_default=sa.text("true")),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('update_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name='initiatives_oaes_pkey'),
        sa.UniqueConstraint('initiative_id', 'oae_id', name='initiatives_oaes_unique'),
        schema='plan'
    )
    op.create_foreign_key(
        'initiatives_oaes_oae_id_fkey',
        'initiatives_oaes', 'oae',
        ['oae_id'], ['id'],
        source_schema='plan', referent_schema='public'
    )
    op.create_foreign_key(
        'initiatives_oaes_subdimensions_id_fkey',
        'initiatives_oaes', 'subdimensions',
        ['subdimension_id'], ['id'],
        source_schema='plan', referent_schema='plan'
    )

    op.create_table(
        'activities_milestones',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('initiative_oae_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('label', sa.Text(), nullable=True),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('start_date', sa.TIMESTAMP(), nullable=True),
        sa.Column('end_date', sa.TIMESTAMP(), nullable=True),
        sa.Column('observation', sa.Text(), nullable=True),
        sa.Column('sequence', sa.Integer(), nullable=True),
        sa.Column('type_id', sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column('predefined', sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column('active', sa.Boolean(), nullable=True, server_default=sa.text("true")),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('update_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name='activities_milestones_pkey'),
        schema='plan'
    )
    op.create_foreign_key(
        'activities_milestones_initiative_oae_id_fkey',
        'activities_milestones', 'initiatives_oaes',
        ['initiative_oae_id'], ['id'],
        source_schema='plan', referent_schema='plan'
    )


def downgrade():
    op.drop_table('activities_milestones', schema='plan')
    op.drop_table('initiatives_oaes', schema='plan')
