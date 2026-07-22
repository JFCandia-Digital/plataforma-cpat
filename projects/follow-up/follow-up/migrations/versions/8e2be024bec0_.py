"""empty message

Revision ID: 8e2be024bec0
Revises: cdce4f5fa8df
Create Date: 2025-03-14 15:18:19.792035

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '8e2be024bec0'
down_revision = 'cdce4f5fa8df'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('subgroup',
                    sa.Column('id', sa.UUID(), primary_key=True, nullable=False),
                    sa.Column('name', sa.String(length=255), nullable=False),
                    sa.Column('active', sa.Boolean(), nullable=True),
                    sa.Column('created_at', sa.DateTime(), nullable=False),
                    sa.Column('update_at', sa.DateTime(), nullable=False),
                    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True))

    op.create_table('oae_subgroup',
                    sa.Column('id', sa.UUID(), primary_key=True, nullable=False),
                    sa.Column('oae_id', sa.UUID(), nullable=False),
                    sa.Column('subgroup_id', sa.UUID(), nullable=False),
                    sa.Column('active', sa.Boolean(), nullable=True),
                    sa.Column('created_at', sa.DateTime(), nullable=False),
                    sa.Column('update_at', sa.DateTime(), nullable=False),
                    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
                    sa.ForeignKeyConstraint(['oae_id'], ['oae.id'], ),
                    sa.ForeignKeyConstraint(['subgroup_id'], ['subgroup.id'], ))

    op.execute("""CREATE TABLE IF NOT EXISTS public.form_oae_subgroup (
                    id bigserial NOT NULL,
                    form_id uuid NOT NULL,
                    oae_subgroup_id uuid NOT NULL,
                    active bool null default true,
                    created_at timestamp NOT NULL,
                    update_at timestamp NOT NULL,
                    deleted_at timestamptz NULL,
                    CONSTRAINT form_oae_subgroup_pkey PRIMARY KEY (id),
                    CONSTRAINT form_oae_subgroup_form_id_fkey FOREIGN KEY (form_id) REFERENCES public.form(id),
                    CONSTRAINT form_oae_subgroup_oae_subgroup_id_fkey FOREIGN KEY (oae_subgroup_id) REFERENCES public.oae_subgroup(id)
                    );""")

    op.execute("""CREATE TABLE IF NOT EXISTS public.form_oae_weighing (
                    id bigserial NOT NULL,
                    form_id uuid NOT NULL,
                    oae_id uuid NOT NULL,
                    weighing int4 NOT null default 0,
                    state bool null default false,
                    active bool null default true,
                    created_at timestamp NOT NULL,
                    update_at timestamp NOT NULL,
                    deleted_at timestamptz NULL,
                    CONSTRAINT form_oae_weighing_pkey PRIMARY KEY (id),
                    CONSTRAINT form_oae_weighing_form_id_fkey FOREIGN KEY (form_id) REFERENCES public.form(id),
                    CONSTRAINT form_oae_weighing_oae_id_fkey FOREIGN KEY (oae_id) REFERENCES public.oae(id)
                    );""")

def downgrade():
    pass
