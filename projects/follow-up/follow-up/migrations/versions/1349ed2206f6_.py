"""empty message

Revision ID: 1349ed2206f6
Revises: ab5bc27231fa
Create Date: 2025-03-11 11:01:31.732763

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '1349ed2206f6'
down_revision = 'ab5bc27231fa'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""drop table if exists public.oae_group;""")
    op.execute("""
                CREATE TABLE public.oae_group (
                        id uuid NOT NULL,
                        "name" varchar(2) NOT NULL,
                        active bool NULL,
                        created_at timestamp(6) NOT NULL,
                        update_at timestamp(6) NOT NULL,
                        deleted_at timestamptz(6) NULL,
                        CONSTRAINT oae_group_pkey PRIMARY KEY (id)
                    );""")
    op.execute("""
                ALTER TABLE public.period_initiative_oae_group 
                ADD CONSTRAINT period_initiative_oae_group_oae_group_id_fkey FOREIGN KEY (oae_group_id) 
                REFERENCES public.oae_group(id);""")


def downgrade():
   pass