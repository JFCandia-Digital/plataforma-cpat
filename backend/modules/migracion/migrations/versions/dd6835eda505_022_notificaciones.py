"""022 notificaciones

Revision ID: dd6835eda505
Revises: 3d057de91042
Create Date: 2023-07-13 09:53:46.755550

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'dd6835eda505'
down_revision = '3d057de91042'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'notifications',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('subject', sa.String(255), nullable=False),
        sa.Column('body', sa.String(500), nullable=False),
        sa.Column('from_id', sa.Integer, nullable=False),
        sa.Column('template_id', sa.Integer, nullable=True),
        sa.Column('created_date', sa.DateTime, nullable=True),
        sa.Column('send_date', sa.DateTime, nullable=True),
        sa.Column('updated_by', sa.Integer, nullable=True),
        sa.Column('updated_date', sa.DateTime, nullable=True),
    schema='cpat')

    op.create_table(
        'recipients',
        sa.Column('recipient_id', sa.Integer),
        sa.Column('recipient_type', sa.String(255), nullable=False),
        sa.Column('notification_id', sa.String(255), nullable=False),
        sa.ForeignKeyConstraint(columns=['notification_id'], 
                                refcolumns=['cpat.notifications.id'], 
                                ondelete='CASCADE'),
    schema='cpat')


def downgrade() -> None:
    pass
    # op.drop_table('notifications', schema='cpat')
    # op.drop_table('recipients', schema='cpat')
