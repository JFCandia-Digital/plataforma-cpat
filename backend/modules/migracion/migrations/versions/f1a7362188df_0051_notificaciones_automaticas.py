"""0051 notificaciones_automaticas

Revision ID: f1a7362188df
Revises: 07189b876c68
Create Date: 2023-08-14 16:54:36.132363

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f1a7362188df'
down_revision = '07189b876c68'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('notificaciones_automaticas',
                    sa.Column('id', sa.Integer, primary_key=True, autoincrement=True),
                    sa.Column('subject', sa.String(255), nullable=False),
                    sa.Column('body', sa.String(500), nullable=False),
                    sa.Column('from_id', sa.Integer, nullable=True),
                    sa.Column('template_id', sa.Integer, nullable=True),
                    sa.Column('created_date', sa.String(255), nullable=False),
                    sa.Column('send_date', sa.String(255), nullable=True),
                    sa.Column('updated_by', sa.Integer, nullable=False),
                    sa.Column('updated_date', sa.String(255), nullable=False),
                    sa.Column('is_active', sa.Boolean, nullable=False, default=True),
                schema='cpat'
                )


def downgrade() -> None:
    op.drop_table('notificaciones_automaticas', schema='cpat')
