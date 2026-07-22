"""empty message

Revision ID: a693d7c316c3
Revises: c79511da144e
Create Date: 2026-01-20 13:41:55.773763

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a693d7c316c3'
down_revision = 'c79511da144e'
branch_labels = None
depends_on = None


def upgrade():
    op.execute(""" DROP FUNCTION IF EXISTS public.insert_period_subgroup(uuid, uuid, _text, _text, _text); """)
    op.execute(""" 
            CREATE OR REPLACE FUNCTION public.insert_period_subgroup(_period_id uuid, _plans text[] DEFAULT NULL::text[], _forms text[] DEFAULT NULL::text[], _implementations text[] DEFAULT NULL::text[])
             RETURNS json
             LANGUAGE plpgsql
            AS $function$
                    DECLARE
                        _result JSON;
                        _inssql varchar := '';
                    BEGIN
                        DELETE FROM period_plan WHERE period_id = _period_id AND period_oae_state_id NOT IN (1, 5);
                        DELETE FROM period_oae WHERE period_id = _period_id AND period_oae_state_id NOT IN (1, 5);
                        DELETE FROM period_implementation WHERE period_id = _period_id AND period_oae_state_id NOT IN (1, 5);

                        INSERT INTO period_plan (id, oae_id, period_id, period_oae_state_id, active, created_at, update_at)
                            SELECT DISTINCT ON (os.oae_id)
                                gen_random_uuid(), os.oae_id, _period_id, 5, true, now(), now()
                            FROM oae_subgroup os
                            WHERE os.deleted_at IS NULL
                              AND NOT EXISTS (
                                  SELECT 1 FROM period_plan pp 
                                  WHERE pp.oae_id = os.oae_id AND pp.period_id = _period_id
                              );

                        INSERT INTO period_oae (id, oae_id, period_id, period_oae_state_id, active, created_at, update_at)
                            SELECT DISTINCT ON (os.oae_id)
                                gen_random_uuid(), os.oae_id, _period_id, 5, true, now(), now()
                            FROM oae_subgroup os
                            WHERE os.deleted_at IS NULL
                              AND NOT EXISTS (
                                  SELECT 1 FROM period_oae po
                                  WHERE po.oae_id = os.oae_id AND po.period_id = _period_id
                              );

                        INSERT INTO period_implementation (id, oae_id, period_id, period_oae_state_id, active, created_at, update_at)
                            SELECT DISTINCT ON (os.oae_id)
                                gen_random_uuid(), os.oae_id, _period_id, 5, true, now(), now()
                            FROM oae_subgroup os
                            WHERE os.deleted_at IS NULL
                              AND NOT EXISTS (
                                  SELECT 1 FROM period_implementation pim
                                  WHERE pim.oae_id = os.oae_id AND pim.period_id = _period_id
                              );

                        IF _plans IS NOT NULL AND array_length(_plans, 1) > 0 THEN
                            UPDATE period_plan 
                            SET period_oae_state_id = 1, update_at = now()
                            WHERE period_id = _period_id 
                              AND oae_id IN (
                                  SELECT os.oae_id 
                                  FROM oae_subgroup os 
                                  WHERE os.subgroup_id = ANY(_plans::UUID[])
                              );
                        END IF;
                        IF _forms IS NOT NULL AND array_length(_forms, 1) > 0 THEN
                            UPDATE period_oae 
                            SET period_oae_state_id = 1, update_at = now()
                            WHERE period_id = _period_id 
                              AND oae_id IN (
                                  SELECT os.oae_id 
                                  FROM oae_subgroup os 
                                  WHERE os.subgroup_id = ANY(_forms::UUID[])
                              );
                        END IF;
                        IF _implementations IS NOT NULL AND array_length(_implementations, 1) > 0 THEN
                            UPDATE period_implementation
                            SET period_oae_state_id = 1, update_at = now()
                            WHERE period_id = _period_id 
                              AND oae_id IN (
                                  SELECT os.oae_id 
                                  FROM oae_subgroup os 
                                  WHERE os.subgroup_id = ANY(_implementations::UUID[])
                              );
                        END IF;
                         _result := json_build_object('status', 'success', 'period_id', _period_id);
                        RETURN _result;
                    EXCEPTION
                        WHEN OTHERS THEN
                            _inssql = 'Severe error detected in insert_period_subgroup: ' || SQLERRM || ';';
                            raise notice '%', _inssql::text;
                            _result := json_build_object(
                                        'status', 'error', 
                                        'period_id', _period_id,
                                        'message', SQLERRM 
                                    );
                            RETURN _result;
                    END;
                    $function$;
        """)

def downgrade():
    op.execute(""" DROP FUNCTION IF EXISTS public.insert_period_subgroup(uuid, _text, _text, _text); """)
