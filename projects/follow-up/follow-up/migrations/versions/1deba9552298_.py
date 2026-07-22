"""empty message

Revision ID: 1deba9552298
Revises: d51ecc0e4d99
Create Date: 2025-08-14 17:49:59.431822

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '1deba9552298'
down_revision = 'd51ecc0e4d99'
branch_labels = None
depends_on = None


def upgrade():

    op.execute("DROP VIEW IF EXISTS plan.v_resultados")

    op.execute("DROP TABLE IF EXISTS plan.criteria_scores_oaes")

    op.create_table(
        'subdimensions_scores_oaes',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('subdimension_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('oae_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('score_max', sa.Integer(), nullable=True),
        sa.Column('score_oae', sa.Integer(), nullable=True),
        sa.Column('score_weighing', sa.String(), nullable=True),
        sa.Column('score_level', sa.String(), nullable=True),
        sa.Column('score_percentage', sa.Numeric(5, 2), nullable=True),
        sa.Column('active', sa.Boolean(), nullable=True, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('update_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name='subdimensions_scores_oaes_pkey'),
        sa.UniqueConstraint('subdimension_id', 'oae_id', name='subdimensions_scores_oaes_unique'),
        sa.ForeignKeyConstraint(['subdimension_id'], ['plan.subdimensions.id'], name='subdimensions_scores_oaes_criteria_id_fkey'),
        sa.ForeignKeyConstraint(['oae_id'], ['public.oae.id'], name='subdimensions_scores_oaes_oae_id_fkey'),
        schema='plan'
    )


def downgrade():
    op.drop_table('subdimensions_scores_oaes', schema='plan')
