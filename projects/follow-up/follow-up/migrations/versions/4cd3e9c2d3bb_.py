"""empty message

Revision ID: 4cd3e9c2d3bb
Revises: 8896f3fb492e
Create Date: 2025-11-26 11:51:36.300263

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = '4cd3e9c2d3bb'
down_revision = '8896f3fb492e'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" CREATE SCHEMA report; """)
    op.execute(
        """
        CREATE TABLE report.reports (
            id uuid NOT NULL,
            "label" varchar(80) NOT NULL,
            "name" text NOT NULL,
            description text NULL,
            filters json NULL,
            "extension" json NULL,
            "sequence" int4 NULL,
            active bool DEFAULT false NULL,
            created_at timestamp NOT NULL,
            update_at timestamp NOT NULL,
            deleted_at timestamptz NULL,
            CONSTRAINT reports_pkey PRIMARY KEY (id)
        );
        """
    )
    op.execute(
        """
        CREATE TABLE report.reports_profiles (
            id uuid NOT NULL,
            report_id uuid NOT NULL,
            role_id uuid NULL,
            law_id uuid NULL,
            active bool DEFAULT false NULL,
            created_at timestamp NOT NULL,
            update_at timestamp NOT NULL,
            deleted_at timestamptz NULL,
            CONSTRAINT reports_profiles_pkey PRIMARY KEY (id),
            CONSTRAINT reports_profiles_unique UNIQUE (report_id, role_id, law_id)
        );
        """
    )

def downgrade():
    op.execute(
        """
        DROP SCHEMA IF EXISTS report;
        """
    )
    op.execute(
        """
        DROP TABLE IF EXISTS report.reports_profiles;
        """
    )
    op.execute(
        """
        DROP TABLE IF EXISTS report.reports;
        """
    )