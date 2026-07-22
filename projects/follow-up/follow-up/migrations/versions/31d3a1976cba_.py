"""empty message

Revision ID: 31d3a1976cba
Revises: 0973cef4f044
Create Date: 2025-04-07 10:56:27.831885

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '31d3a1976cba'
down_revision = '0973cef4f044'
branch_labels = None
depends_on = None


def upgrade():
    op.execute('ALTER TABLE question DROP COLUMN IF EXISTS text_response;')
    op.execute('ALTER TABLE question DROP COLUMN IF EXISTS denominator_response;')
    op.execute('ALTER TABLE question DROP COLUMN IF EXISTS numerator_response;')
    op.execute('ALTER TABLE question DROP COLUMN IF EXISTS order_question;')

    op.execute('ALTER TABLE form DROP COLUMN IF EXISTS weighing;')
    op.execute('ALTER TABLE form DROP COLUMN IF EXISTS state;')
    op.execute('DROP TYPE IF EXISTS public."form_state_enum";')
    op.execute('ALTER TABLE public.form ADD published boolean DEFAULT false;')




def downgrade():
    op.execute('ALTER TABLE question ADD COLUMN IF NOT EXISTS text_response TEXT;')
    op.execute('UPDATE question SET text_response = \'\' WHERE text_response IS NULL;')
    op.execute('ALTER TABLE question ALTER COLUMN text_response SET NOT NULL;')

    op.execute('ALTER TABLE question ADD COLUMN IF NOT EXISTS denominator_response INT4 NULL;')
    op.execute('ALTER TABLE question ADD COLUMN IF NOT EXISTS numerator_response INT4 NULL;')
    op.execute('ALTER TABLE question ADD COLUMN IF NOT EXISTS order_question INT4 DEFAULT 0 NOT NULL;')

    op.execute('ALTER TABLE form ADD COLUMN IF NOT EXISTS weighing INT4 NULL;')
    op.execute('ALTER TABLE form DROP COLUMN IF EXISTS published;')
    op.execute('''
        CREATE TYPE public."form_state_enum" AS ENUM ('POR_COMENZAR', 'EN_PROCESO', 'COMPLETADO');
    ''')
    op.execute('ALTER TABLE form ADD COLUMN IF NOT EXISTS state public."form_state_enum" NULL;')







