"""empty message

Revision ID: 0973cef4f044
Revises: f14ed9164804
Create Date: 2025-04-04 11:46:06.186506

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0973cef4f044'
down_revision = 'f14ed9164804'
branch_labels = None
depends_on = None



def upgrade():
    op.execute("""
    CREATE OR REPLACE FUNCTION public.f_registry_weighing_questions(_form_id character varying)
    RETURNS integer
    LANGUAGE plpgsql
    AS $function$
        declare
            _inssql varchar := '';
            _id_quesions varchar := '';
            _count_questions integer := 0;
            _weighing_question decimal(10,1) := 0;

        -- select * from public.f_registry_weighing_questions('b3e8a0b6-c74a-4e78-93e6-ed4062eb7570')
        begin
            SET datestyle='ISO, DMY';

            -- Verificar si el formulario
            if((select count(1) from public.form ff where ff.id::text = _form_id and ff.deleted_at is null) = 0) then
                return 404;
            end if;

            select count(1) from public."section" s 
            join public.question q on q.section_id = s.id 
            where s.form_id::text = _form_id and s.deleted_at is null and q.deleted_at is null 
            into _count_questions;

            _weighing_question = (100::numeric / _count_questions);

            --raise notice '_count_questions: %', _count_questions;
            --raise notice '_weighing_question: %', _weighing_question;

            UPDATE public.question SET weighing = _weighing_question 
            WHERE id in (
                select q."id" from public."section" s 
                join public.question q on q.section_id = s.id 
                where s.form_id::text = _form_id and s.deleted_at is null and q.deleted_at is null
            );

            return 200;
        exception
            when others then
                _inssql = 'Error grave f_registry_weighing_questions: ' || SQLERRM || ';';
                raise notice '%', _inssql::text;
                return 500;
        end;
    $function$;
    """)

def downgrade():
    op.execute("""DROP FUNCTION IF EXISTS public.f_registry_weighing_questions(character varying);""")

