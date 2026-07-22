"""empty message

Revision ID: 61933d11f4ce
Revises: 2aa7f70d6a5b
Create Date: 2025-06-26 15:26:02.186417

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '61933d11f4ce'
down_revision = '2aa7f70d6a5b'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("DELETE FROM recipients;")

    op.alter_column(
        'recipients',
        'notification_id',
        type_=sa.UUID(),
        postgresql_using='notification_id::uuid'
    )

    op.alter_column(
        'recipients',
        'user_id',
        type_=sa.UUID(),
        postgresql_using='user_id::uuid'
    )

    op.create_foreign_key(
        'fk_recipients_notification_id',
        source_table='recipients',
        referent_table='notifications',
        local_cols=['notification_id'],
        remote_cols=['id'],
    )

    op.create_foreign_key(
        'fk_recipients_user_id',
        source_table='recipients',
        referent_table='users',
        local_cols=['user_id'],
        remote_cols=['id'],
    )

def downgrade():
    op.drop_constraint('fk_recipients_notification_id', 'recipients', type_='foreignkey')
    op.drop_constraint('fk_recipients_user_id', 'recipients', type_='foreignkey')