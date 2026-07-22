"""empty message

Revision ID: 589c9823a042
Revises: 7f635502ffe6
Create Date: 2026-04-27 11:01:01.673914

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '589c9823a042'
down_revision = '7f635502ffe6'
branch_labels = None
depends_on = None



def upgrade():
    op.create_table(
        'generated_files',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('oae_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('period_id', postgresql.UUID(as_uuid=True), nullable=False), 
        sa.Column('type_file',sa.VARCHAR(length=25), nullable=False),
        sa.Column('name',sa.VARCHAR(length=25), nullable=False),
        sa.Column('active', sa.Boolean(), nullable=True, server_default=sa.text('true')),
        sa.Column('created_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('update_at', sa.TIMESTAMP(), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),

        sa.UniqueConstraint('oae_id','period_id','type_file', name='type_file_unq'),
        sa.PrimaryKeyConstraint('id', name='generated_files_pkey'),

        sa.ForeignKeyConstraint(
            ['oae_id'], ['public.oae.id'], 
            name='gf_oae_id_fkey'
        ),
        sa.ForeignKeyConstraint(
            ['period_id'], ['public.period.id'], 
            name='gf_period_id_fkey'
        ),
        schema='public'
    )

def downgrade():
    op.drop_table('generated_files', schema='public')






