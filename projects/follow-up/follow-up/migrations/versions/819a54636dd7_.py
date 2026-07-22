"""empty message

Revision ID: 819a54636dd7
Revises: 1cd892187920
Create Date: 2026-01-19 10:29:46.214033

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '819a54636dd7'
down_revision = '1cd892187920'
branch_labels = None
depends_on = None



def upgrade():
    op.execute("""
        INSERT INTO public.period_oae_state (id, name, active, created_at, update_at, deleted_at)
        VALUES (5, 'No aplica', True, '2025-03-01 08:09:16', '2025-03-01 08:09:16', NULL);
    """)

    op.execute("""
        ALTER TABLE public.period_oae
        ALTER COLUMN period_oae_state_id SET DEFAULT 5;
    """)

    op.execute("""
        ALTER TABLE public.period_plan
        ALTER COLUMN period_oae_state_id SET DEFAULT 5;
    """)

    op.create_table(
        "period_implementation",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("oae_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("period_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "period_oae_state_id",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("5"),
        ),
        sa.Column("sent_at", sa.TIMESTAMP, nullable=True),
        sa.Column('active', sa.Boolean, nullable=True),
        sa.Column('created_at', sa.TIMESTAMP, nullable=False),
        sa.Column('update_at', sa.TIMESTAMP, nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),

        sa.UniqueConstraint(
            "oae_id",
            "period_id",
            "period_oae_state_id",
            name="period_implementation_unq",
        ),

        sa.ForeignKeyConstraint(
            ["oae_id"],
            ["public.oae.id"],
            name="period_implementation_oae_id_fkey",
        ),
        sa.ForeignKeyConstraint(
            ["period_id"],
            ["public.period.id"],
            name="period_implementation_period_id_fkey",
        ),
        sa.ForeignKeyConstraint(
            ["period_oae_state_id"],
            ["public.period_oae_state.id"],
            name="period_implementation_oae_state_id_fkey",
        ),

        schema="public",
    )


def downgrade():
    op.drop_table("period_implementation", schema="public")

    op.execute("""
        ALTER TABLE public.period_oae
        ALTER COLUMN period_oae_state_id SET DEFAULT 1;
    """)

    op.execute("""
        ALTER TABLE public.period_plan
        ALTER COLUMN period_oae_state_id SET DEFAULT 1;
    """)

    op.execute("""
        DELETE FROM public.period_oae_state
        WHERE id = 5;
    """)