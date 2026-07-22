"""empty message

Revision ID: 24e5efcd1f03
Revises: cf272be29877
Create Date: 2026-01-06 12:51:35.306632

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '24e5efcd1f03'
down_revision = 'cf272be29877'
branch_labels = None
depends_on = None


def upgrade():
    op.execute('ALTER TABLE report.reports ADD COLUMN file_name TEXT DEFAULT NULL;')
    op.execute("""
        UPDATE report.reports
        SET 
            extension = '["xlsx", "csv"]'::jsonb,
            file_name = 'detalle_formularios',
            filters = '{"institutions": []}'::jsonb
        WHERE id = '83f98db8-1b99-41a2-861e-7e97c1cdff70';
    """)

def downgrade():
    op.execute('ALTER TABLE report.reports DROP COLUMN file_name;')