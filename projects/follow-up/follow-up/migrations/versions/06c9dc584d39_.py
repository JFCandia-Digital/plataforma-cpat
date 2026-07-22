"""empty message

Revision ID: 06c9dc584d39
Revises: 8ae345020f5b
Create Date: 2026-03-02 17:08:14.434156

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '06c9dc584d39'
down_revision = '8ae345020f5b'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        'implementation_results',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('oae_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('initiative_oae_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('activity_milestone_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('response', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('active', sa.Boolean(), nullable=True, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('update_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        
        sa.PrimaryKeyConstraint('id', name='implementation_results_pkey'),
        sa.UniqueConstraint('oae_id', 'initiative_oae_id', name='implementation_results_unique_initiative_oae'),
        sa.ForeignKeyConstraint(
            ['oae_id'],
            ['public.oae.id'],
            name='implementation_results_oae_id_fkey'
        ),
        sa.ForeignKeyConstraint(
            ['activity_milestone_id'],
            ['plan.activities_milestones.id'],
            name='implementation_results_milestone_id_fkey'
        ),
        sa.ForeignKeyConstraint(
            ['initiative_oae_id'],
            ['plan.initiatives_oaes.id'],
            name='implementation_results_initiative_id_fkey'
        ),
        schema='public'
    )

def downgrade():
    op.drop_table('implementation_results', schema='public')