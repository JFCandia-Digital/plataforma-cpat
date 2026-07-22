"""empty message

Revision ID: f749ad4cb710
Revises: dfb976f6c86d
Create Date: 2025-07-29 11:00:21.270935

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'f749ad4cb710'
down_revision = 'dfb976f6c86d'
branch_labels = None
depends_on = None


def upgrade():

    op.execute("CREATE SCHEMA IF NOT EXISTS plan;")

    op.create_table(
        'dimensions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('law_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.Text, nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('label', sa.Text, nullable=False),
        sa.Column('sequence', sa.Integer, nullable=True),
        sa.Column('active', sa.Boolean, nullable=True, server_default=sa.text('true')),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('update_at', sa.DateTime, nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint('law_id', 'name', name='dimensions_unique'),
        sa.UniqueConstraint('label', name='dimensions_unique_1'),
        sa.ForeignKeyConstraint(['law_id'], ['public.law.id']),
        schema='plan'
    )

    op.create_table(
        'instruments',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('dimension_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.Text, nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('label', sa.Text, nullable=True),
        sa.Column('sequence', sa.Integer, nullable=True),
        sa.Column('active', sa.Boolean, nullable=True, server_default=sa.text('true')),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('update_at', sa.DateTime, nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint('dimension_id', 'name', name='instruments_unique'),
        sa.UniqueConstraint('label', name='instruments_unique_1'),
        sa.ForeignKeyConstraint(['dimension_id'], ['plan.dimensions.id']),
        schema='plan'
    )

    op.create_table(
        'subdimensions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('instrument_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.Text, nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('threshold_1', sa.Integer, nullable=True),
        sa.Column('threshold_2', sa.Integer, nullable=True),
        sa.Column('threshold_3', sa.Integer, nullable=True),
        sa.Column('threshold_4', sa.Integer, nullable=True),
        sa.Column('sequence', sa.Integer, nullable=True),
        sa.Column('active', sa.Boolean, nullable=True, server_default=sa.text('true')),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('update_at', sa.DateTime, nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint('instrument_id', 'name', name='subdimensions_unique'),
        sa.ForeignKeyConstraint(['instrument_id'], ['plan.instruments.id']),
        schema='plan'
    )

    op.create_table(
        'criteria',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('subdimension_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.Text, nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('label', sa.Text, nullable=True),
        sa.Column('active', sa.Boolean, nullable=True, server_default=sa.text('true')),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('update_at', sa.DateTime, nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint('subdimension_id', 'name', name='criteria_unique'),
        sa.ForeignKeyConstraint(['subdimension_id'], ['plan.subdimensions.id']),
        schema='plan'
    )

    op.create_table(
        'criteria_scores_oaes',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('criteria_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('oae_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('score_max', sa.Integer, nullable=True),
        sa.Column('score_oae', sa.Integer, nullable=True),
        sa.Column('score_weighing', sa.String, nullable=True),
        sa.Column('score_level', sa.String, nullable=True),
        sa.Column('score_percentage', sa.Numeric(5, 2), nullable=True),
        sa.Column('active', sa.Boolean, nullable=True, server_default=sa.text('true')),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('update_at', sa.DateTime, nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint('criteria_id', 'oae_id', name='criteria_scores_oaes_unique'),
        sa.ForeignKeyConstraint(['criteria_id'], ['plan.criteria.id']),
        sa.ForeignKeyConstraint(['oae_id'], ['public.oae.id']),
        schema='plan'
    )

    op.create_table(
        'criteria_questions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('criteria_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.Text, nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('active', sa.Boolean, nullable=True, server_default=sa.text('true')),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('update_at', sa.DateTime, nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint('criteria_id', 'name', name='criteria_questions_unique'),
        sa.ForeignKeyConstraint(['criteria_id'], ['plan.criteria.id']),
        schema='plan'
    )

    op.create_table(
        'questions_results',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('criteria_question_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('oae_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('result', sa.Text, nullable=False),
        sa.Column('result_weighing', sa.Integer, nullable=True),
        sa.Column('result_level', sa.String, nullable=True),
        sa.Column('active', sa.Boolean, nullable=True, server_default=sa.text('true')),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('update_at', sa.DateTime, nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['criteria_question_id'], ['plan.criteria_questions.id']),
        sa.ForeignKeyConstraint(['oae_id'], ['public.oae.id']),
        schema='plan'
    )


def downgrade():
    op.drop_table('questions_results', schema='plan')
    op.drop_table('criteria_questions', schema='plan')
    op.drop_table('criteria_scores_oaes', schema='plan')
    op.drop_table('criteria', schema='plan')
    op.drop_table('subdimensions', schema='plan')
    op.drop_table('instruments', schema='plan')
    op.drop_table('dimensions', schema='plan')
