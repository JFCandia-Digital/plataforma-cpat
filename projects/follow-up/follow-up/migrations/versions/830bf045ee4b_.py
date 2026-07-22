"""empty message

Revision ID: 830bf045ee4b
Revises: c9af0db441ad
Create Date: 2025-08-25 15:50:26.456085

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '830bf045ee4b'
down_revision = 'c9af0db441ad'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("DROP TABLE IF EXISTS plan.subdimensions_scores_oaes")

    op.create_table(
        'subdimensions_scores_oaes',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('subdimension_id', sa.UUID(), nullable=False),
        sa.Column('oae_id', sa.UUID(), nullable=False),
        sa.Column('prioritized', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('score_max', sa.Integer(), nullable=True),
        sa.Column('score_oae', sa.Integer(), nullable=True),
        sa.Column('score_weighing', sa.String(), nullable=True),
        sa.Column('score_level', sa.String(), nullable=True),
        sa.Column('score_percentage', sa.Numeric(5, 2), nullable=True),
        sa.Column('score_detail', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('not_applicable', sa.Boolean(), nullable=False, server_default=sa.text('false')),

        sa.Column('active', sa.Boolean(), nullable=True, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('update_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name='subdimensions_scores_oaes_pkey'),
        sa.UniqueConstraint('subdimension_id', 'oae_id', name='subdimensions_scores_oaes_unique'),
        sa.ForeignKeyConstraint(
            ['subdimension_id'],
            ['plan.subdimensions.id'],
            name='subdimensions_scores_oaes_criteria_id_fkey'
        ),
        sa.ForeignKeyConstraint(
            ['oae_id'],
            ['public.oae.id'],
            name='subdimensions_scores_oaes_oae_id_fkey'
        ),
        schema='plan'
    )

    op.add_column('subdimensions', sa.Column('weighter', sa.String(), nullable=True), schema='plan')


def downgrade():
    op.drop_column('subdimensions', 'weighter', schema='plan')
    op.drop_table('subdimensions_scores_oaes', schema='plan')