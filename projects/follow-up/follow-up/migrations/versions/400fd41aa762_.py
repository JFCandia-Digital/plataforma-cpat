"""empty message

Revision ID: 400fd41aa762
Revises: f782ef3c29f6
Create Date: 2025-12-01 15:51:28.117159

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '400fd41aa762'
down_revision = 'f782ef3c29f6'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        """
        DROP TABLE IF EXISTS history.forms_history;
        """
    )
    op.execute(
        """
        CREATE TABLE history.forms_history (
            id uuid NOT NULL,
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
        DROP TABLE IF EXISTS history.plans_history;
        """
    )
    op.execute(
        """
        CREATE TABLE history.plans_history (
            id uuid NOT NULL,
            law_id uuid NOT NULL,
            law_name text NOT NULL,
            period_id uuid NOT NULL,
            period_name text NOT NULL,
            period_sent_at timestamp NULL,
            oae_id uuid NOT NULL,
            oae_code text NOT NULL,
            oae_name text NOT NULL,
            plan_metadata json NULL,
            anio int4 NOT NULL,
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
    pass
