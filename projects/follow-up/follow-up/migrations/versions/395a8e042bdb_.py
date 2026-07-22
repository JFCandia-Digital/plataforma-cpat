"""empty message

Revision ID: 395a8e042bdb
Revises: b364957e92e5
Create Date: 2025-11-28 09:10:42.827611

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '395a8e042bdb'
down_revision = 'b364957e92e5'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE SCHEMA IF NOT EXISTS history;")
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS history.forms_history(
            id bigserial NOT NULL,
            law_id uuid NOT NULL,
            law_name text NOT NULL,
            period_id uuid NOT NULL,
            period_name text NOT NULL,
            period_sent_at timestamp NULL,
            oae_id uuid NOT NULL,
            oae_code text NOT NULL,
            oae_name text NOT NULL,
            form_id uuid NULL,
            law_metadata json NULL,
            form_metadata json NULL,
            active bool NULL,
            created_at timestamp NOT NULL,
            update_at timestamp NOT NULL,
            deleted_at timestamptz NULL,
            CONSTRAINT forms_history_pkey PRIMARY KEY (id),
            CONSTRAINT forms_history_unique UNIQUE (law_id, period_id, oae_id, form_id)
        );
        """
    )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS history.plans_history(
            id bigserial NOT NULL,
            law_id uuid NOT NULL,
            law_name text NOT NULL,
            period_id uuid NOT NULL,
            period_name text NOT NULL,
            period_sent_at timestamp NULL,
            oae_id uuid NOT NULL,
            oae_code text NOT NULL,
            oae_name text NOT NULL,
            plan_metadata json NULL,
            anio integer not NULL,
            active bool NULL,
            created_at timestamp NOT NULL,
            update_at timestamp NOT NULL,
            deleted_at timestamptz NULL,
            CONSTRAINT plans_history_pkey PRIMARY KEY (id),
            CONSTRAINT plans_history_unique UNIQUE (law_id, period_id, oae_id)
        );
        """
    )


def downgrade():
    op.execute("DROP TABLE IF EXISTS history.plans_history;")
    op.execute("DROP TABLE IF EXISTS history.forms_history;")
    op.execute("DROP SCHEMA IF EXISTS history CASCADE;")
