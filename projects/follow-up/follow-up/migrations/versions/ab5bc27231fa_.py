"""empty message

Revision ID: ab5bc27231fa
Revises: 92067cc39cad
Create Date: 2025-03-06 16:57:41.495707

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'ab5bc27231fa'
down_revision = '92067cc39cad'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        ALTER TABLE public.period_initiative_oae_group 
        DROP CONSTRAINT period_initiative_oae_group_oae_group_id_fkey;""")
    op.execute("""drop table if exists public.oae_group;""")

    op.create_table('group',
                    sa.Column('id', sa.UUID(), primary_key=True, nullable=False),
                    sa.Column('name', sa.String(length=255), nullable=False),
                    sa.Column('active', sa.Boolean(), nullable=True),
                    sa.Column('created_at', sa.DateTime(), nullable=False),
                    sa.Column('update_at', sa.DateTime(), nullable=False),
                    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True))

    op.create_table('oae_group',
                    sa.Column('id', sa.UUID(), primary_key=True, nullable=False),
                    sa.Column('oae_id', sa.UUID(), nullable=False),
                    sa.Column('group_id', sa.UUID(), nullable=False),
                    sa.Column('active', sa.Boolean(), nullable=True),
                    sa.Column('created_at', sa.DateTime(), nullable=False),
                    sa.Column('update_at', sa.DateTime(), nullable=False),
                    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
                    sa.ForeignKeyConstraint(['oae_id'], ['oae.id'], ),
                    sa.ForeignKeyConstraint(['group_id'], ['group.id'], ))


def downgrade():
    op.execute("""
            ALTER TABLE public.period_initiative_oae_group 
            ADD CONSTRAINT period_initiative_oae_group_oae_group_id_fkey FOREIGN KEY (oae_group_id) 
            REFERENCES public.oae_group(id);""")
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

