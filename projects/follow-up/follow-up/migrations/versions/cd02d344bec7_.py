"""empty message

Revision ID: cd02d344bec7
Revises: 8e2be024bec0
Create Date: 2025-03-17 10:33:58.401490

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'cd02d344bec7'
down_revision = '8e2be024bec0'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""drop table if exists public.form_oae_subgroup;""")
    op.execute("""drop table if exists public.oae_subgroup;""")
    op.execute("""drop table if exists public.subgroup;""")
    op.execute("""
                CREATE TABLE public.subgroup (
                    id uuid NOT NULL,
                    "name" varchar(255) NOT NULL,
                    active bool NULL,
                    created_at timestamp NOT NULL,
                    update_at timestamp NOT NULL,
                    deleted_at timestamptz NULL,
                    law_id uuid NULL,
                    CONSTRAINT subgroup_pkey PRIMARY KEY (id),
                    CONSTRAINT subgroup_unique UNIQUE (name, law_id),
                    CONSTRAINT subgroup_law_fk FOREIGN KEY (law_id) REFERENCES public.law(id)
                );""")
    op.execute("""
                CREATE TABLE public.form_subgroup (
                    id bigserial NOT NULL,
                    form_id uuid NOT NULL,
                    subgroup_id uuid NOT NULL,
                    active bool DEFAULT true NULL,
                    created_at timestamp NOT NULL,
                    update_at timestamp NOT NULL,
                    deleted_at timestamptz NULL,
                    CONSTRAINT form_subgroup_pkey PRIMARY KEY (id),
                    CONSTRAINT form_subgroup_form_id_fkey FOREIGN KEY (form_id) REFERENCES public.form(id),
                    CONSTRAINT form_subgroup_subgroup_id_fkey FOREIGN KEY (subgroup_id) REFERENCES public.subgroup(id)
                );""")
    op.execute("""
                CREATE TABLE public.oae_subgroup (
                    id uuid NOT NULL,
                    oae_id uuid NOT NULL,
                    subgroup_id uuid NOT NULL,
                    active bool NULL,
                    created_at timestamp NOT NULL,
                    update_at timestamp NOT NULL,
                    deleted_at timestamptz NULL,
                    CONSTRAINT oae_subgroup_pkey PRIMARY KEY (id),
                    CONSTRAINT oae_subgroup_oae_id_fkey FOREIGN KEY (oae_id) REFERENCES public.oae(id),
                    CONSTRAINT oae_subgroup_subgroup_id_fkey FOREIGN KEY (subgroup_id) REFERENCES public.subgroup(id)
                );""")


def downgrade():
    op.execute("""drop table if exists public.form_subgroup;""")
    op.execute("""drop table if exists public.oae_subgroup;""")
    op.execute("""drop table if exists public.subgroup;""")
