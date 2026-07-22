"""empty message

Revision ID: 44dede4ecdf1
Revises: ade409fb2f27
Create Date: 2025-02-26 10:44:51.052871

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '44dede4ecdf1'
down_revision = 'ade409fb2f27'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""CREATE TABLE responses (
        id uuid NOT NULL,
        question_id uuid NULL,
        oae_id uuid NULL,
        item_id uuid NULL,
        metadata json NULL,
        index_question int4 default 1,
        weighing int4 default 0,	
        rut int4 NOT NULL,
        active bool NULL,
        created_at timestamp NOT NULL,
        update_at timestamp NOT NULL,
        deleted_at timestamptz null,
        CONSTRAINT responses_pkey PRIMARY KEY (id),
        CONSTRAINT responses_unq UNIQUE (question_id, oae_id, item_id, index_question),
        CONSTRAINT responses_item_id_fkey FOREIGN KEY (item_id) REFERENCES item(id),
        CONSTRAINT responses_id_oae_fkey FOREIGN KEY (oae_id) REFERENCES oae(id),
        CONSTRAINT responses_question_id_fkey FOREIGN KEY (question_id) REFERENCES question(id));""")

    op.execute("""CREATE UNIQUE INDEX idx_items_questions_unique ON items_questions(item_id, question_id);""")


def downgrade():
    op.execute("""ALTER TABLE responses DROP CONSTRAINT responses_item_id_fkey;""")
    op.execute("""ALTER TABLE responses DROP CONSTRAINT responses_id_oae_fkey;""")
    op.execute("""ALTER TABLE responses DROP CONSTRAINT responses_question_id_fkey""")
    op.execute("""DROP INDEX idx_items_questions_unique""")
    op.execute("""DROP TABLE responses""")