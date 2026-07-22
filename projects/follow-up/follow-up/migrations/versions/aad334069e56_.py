"""empty message

Revision ID: aad334069e56
Revises: 1deba9552298
Create Date: 2025-08-18 09:28:27.154277

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = 'aad334069e56'
down_revision = '1deba9552298'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("DROP VIEW IF EXISTS plan.v_resultados")
    op.execute("DROP VIEW IF EXISTS plan.v_respuestas")
    op.execute("DROP VIEW IF EXISTS plan.v_preguntas")

    op.execute("DROP TABLE IF EXISTS plan.questions_results")
    op.execute("DROP TABLE IF EXISTS plan.criteria_questions")
    op.execute("DROP TABLE IF EXISTS plan.criteria")
    op.execute("DROP TABLE IF EXISTS plan.activities_milestones")
    op.execute("DROP TABLE IF EXISTS plan.initiatives_oaes")
    op.execute("DROP TABLE IF EXISTS plan.activities_catalogs")
    op.execute("DROP TABLE IF EXISTS plan.subdimensions_scores_oaes")
    op.execute("DROP TABLE IF EXISTS plan.subdimensions_questions")


    op.create_table(
        'subdimensions_questions',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('subdimension_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.Text, nullable=False),
        sa.Column('criteria', sa.Text, nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('active', sa.Boolean, nullable=True, server_default="true"),
        sa.Column('created_at', sa.TIMESTAMP, nullable=False),
        sa.Column('update_at', sa.TIMESTAMP, nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('question_id', sa.Integer, nullable=True),
        sa.PrimaryKeyConstraint('id', name='criteria_questions_pkey'),
        sa.UniqueConstraint('subdimension_id', 'name', name='criteria_questions_unique'),
        sa.ForeignKeyConstraint(['subdimension_id'], ['plan.subdimensions.id'],
                                name='criteria_questions_subdimension_id_fkey'),
        schema='plan'
    )

    op.create_table(
        'questions_results',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('question_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('oae_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('result', sa.Text, nullable=False),
        sa.Column('score_result', sa.Integer, nullable=True),
        sa.Column('result_level', sa.String, nullable=True),
        sa.Column('active', sa.Boolean, nullable=True, server_default="true"),
        sa.Column('created_at', sa.TIMESTAMP, nullable=False),
        sa.Column('update_at', sa.TIMESTAMP, nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name='questions_results_pkey'),
        sa.UniqueConstraint('question_id', 'oae_id', name='questions_results_unique'),
        sa.ForeignKeyConstraint(['oae_id'], ['public.oae.id'], name='questions_results_oae_id_fkey'),
        sa.ForeignKeyConstraint(['question_id'], ['plan.subdimensions_questions.id'],
                                name='questions_results_question_id_id_fkey'),
        schema='plan'
    )

    op.create_table(
        'initiatives_oaes',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('subdimension_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('initiative_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('oae_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('responsible_area_id', sa.Text, nullable=True),
        sa.Column('cost_id', sa.Text, nullable=True),
        sa.Column('active', sa.Boolean, nullable=True, server_default="true"),
        sa.Column('created_at', sa.TIMESTAMP, nullable=False),
        sa.Column('update_at', sa.TIMESTAMP, nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name='initiatives_oaes_pkey'),
        sa.UniqueConstraint('initiative_id', 'oae_id', name='initiatives_oaes_unique'),
        sa.ForeignKeyConstraint(['initiative_id'], ['plan.initiatives_catalogs.id'],
                                name='initiatives_oaes_initiatives_catalogs_id_fkey'),
        sa.ForeignKeyConstraint(['oae_id'], ['public.oae.id'], name='initiatives_oaes_oae_id_fkey'),
        schema='plan'
    )

    op.create_table(
        'activities_catalogs',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('initiative_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('label', sa.Text, nullable=True),
        sa.Column('name', sa.Text, nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('type_id', sa.Integer, nullable=False, server_default="1"),
        sa.Column('sequence', sa.Integer, nullable=True),
        sa.Column('active', sa.Boolean, nullable=True, server_default="true"),
        sa.Column('created_at', sa.TIMESTAMP, nullable=False),
        sa.Column('update_at', sa.TIMESTAMP, nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name='activities_catalogs_pkey'),
        sa.UniqueConstraint('initiative_id', 'name', name='activities_catalogs_unique'),
        sa.UniqueConstraint('initiative_id', 'label', name='activities_catalogs_unique2'),
        sa.ForeignKeyConstraint(['initiative_id'], ['plan.initiatives_catalogs.id'],
                                name='activities_catalogs_initiative_id_fkey'),
        schema='plan'
    )

    op.create_table(
        'activities_milestones',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('initiative_oae_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.Text, nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('start_date', sa.TIMESTAMP, nullable=False),
        sa.Column('end_date', sa.TIMESTAMP, nullable=False),
        sa.Column('observations', sa.Text, nullable=True),
        sa.Column('label', sa.Text, nullable=True),
        sa.Column('sequence', sa.Integer, nullable=True),
        sa.Column('type_id', sa.Integer, nullable=False, server_default="1"),
        sa.Column('predefined', sa.Boolean, nullable=False, server_default="false"),
        sa.Column('active', sa.Boolean, nullable=True, server_default="true"),
        sa.Column('created_at', sa.TIMESTAMP, nullable=False),
        sa.Column('update_at', sa.TIMESTAMP, nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name='activities_milestones_pkey'),
        sa.ForeignKeyConstraint(['initiative_oae_id'], ['plan.initiatives_oaes.id'],
                                name='activities_milestones_initiative_oae_id_fkey'),
        schema='plan'
    )

    op.create_table(
        'subdimensions_scores_oaes',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('subdimension_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('oae_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('prioritized', sa.Boolean, nullable=False, server_default="false"),
        sa.Column('score_max', sa.Integer, nullable=True),
        sa.Column('score_oae', sa.Integer, nullable=True),
        sa.Column('score_weighing', sa.String, nullable=True),
        sa.Column('score_level', sa.String, nullable=True),
        sa.Column('score_percentage', sa.Numeric(5, 2), nullable=True),
        sa.Column('active', sa.Boolean, nullable=True, server_default="true"),
        sa.Column('created_at', sa.TIMESTAMP, nullable=False),
        sa.Column('update_at', sa.TIMESTAMP, nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id', name='subdimensions_scores_oaes_pkey'),
        sa.UniqueConstraint('subdimension_id', 'oae_id', name='subdimensions_scores_oaes_unique'),
        sa.ForeignKeyConstraint(['subdimension_id'], ['plan.subdimensions.id'],
                                name='subdimensions_scores_oaes_criteria_id_fkey'),
        sa.ForeignKeyConstraint(['oae_id'], ['public.oae.id'], name='subdimensions_scores_oaes_oae_id_fkey'),
        schema='plan'
    )


def downgrade():
    op.drop_table('subdimensions_scores_oaes', schema='plan')
    op.drop_table('activities_milestones', schema='plan')
    op.drop_table('activities_catalogs', schema='plan')
    op.drop_table('initiatives_oaes', schema='plan')
    op.drop_table('questions_results', schema='plan')
    op.drop_table('subdimensions_questions', schema='plan')