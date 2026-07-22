"""empty message

Revision ID: 889c34739a5e
Revises: 819a54636dd7
Create Date: 2026-01-19 17:47:54.541571

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '889c34739a5e'
down_revision = '819a54636dd7'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE OR REPLACE FUNCTION public.insert_period_subgroup(
            _period_id UUID, 
            _law_id UUID,   
            _plans TEXT[] DEFAULT NULL,
            _forms TEXT[] DEFAULT NULL,
            _implementations TEXT[] DEFAULT NULL
        )
        RETURNS JSON
        LANGUAGE plpgsql
        AS $function$
        DECLARE
            _result JSON;
            _inssql varchar := '';
        BEGIN
            DELETE FROM period_plan 
            WHERE period_id = _period_id 
              AND period_oae_state_id NOT IN (1, 5)
              AND oae_id NOT IN (
                  SELECT os.oae_id FROM oae_subgroup os 
                  WHERE os.subgroup_id = ANY(COALESCE(_plans, '{}'::TEXT[])::UUID[])
              );

            IF _plans IS NOT NULL AND array_length(_plans, 1) > 0 THEN
                INSERT INTO period_plan (id, oae_id, period_id, period_oae_state_id, active, created_at, update_at)
                SELECT gen_random_uuid(), os.oae_id, _period_id, 1, true, now(), now()
                FROM oae_subgroup os
                WHERE os.subgroup_id = ANY(_plans::UUID[])
                  AND NOT EXISTS (
                      SELECT 1 FROM period_plan pp 
                      WHERE pp.oae_id = os.oae_id AND pp.period_id = _period_id
                  );
            END IF;

            DELETE FROM period_oae 
            WHERE period_id = _period_id 
              AND period_oae_state_id NOT IN (1, 5)
              AND oae_id NOT IN (
                  SELECT os.oae_id FROM oae_subgroup os 
                  WHERE os.subgroup_id = ANY(COALESCE(_forms, '{}'::TEXT[])::UUID[])
              );

            IF _forms IS NOT NULL AND array_length(_forms, 1) > 0 THEN
                INSERT INTO period_oae (id, oae_id, period_id, period_oae_state_id, active, created_at, update_at)
                SELECT gen_random_uuid(), os.oae_id, _period_id, 1, true, now(), now()
                FROM oae_subgroup os
                WHERE os.subgroup_id = ANY(_forms::UUID[])
                  AND NOT EXISTS (
                      SELECT 1 FROM period_oae po 
                      WHERE po.oae_id = os.oae_id AND po.period_id = _period_id
                  );
            END IF;

            DELETE FROM period_implementation 
            WHERE period_id = _period_id 
              AND period_oae_state_id NOT IN (1, 5)
              AND oae_id NOT IN (
                  SELECT os.oae_id FROM oae_subgroup os 
                  WHERE os.subgroup_id = ANY(COALESCE(_implementations, '{}'::TEXT[])::UUID[])
              );

            IF _implementations IS NOT NULL AND array_length(_implementations, 1) > 0 THEN
                INSERT INTO period_implementation (id, oae_id, period_id, period_oae_state_id, active, created_at, update_at)
                SELECT gen_random_uuid(), os.oae_id, _period_id, 1, true, now(), now()
                FROM oae_subgroup os
                WHERE os.subgroup_id = ANY(_implementations::UUID[])
                  AND NOT EXISTS (
                      SELECT 1 FROM period_implementation pi 
                      WHERE pi.oae_id = os.oae_id AND pi.period_id = _period_id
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
    op.execute(""" DROP FUNCTION IF EXISTS public.insert_period_subgroup(uuid, uuid, _text, _text, _text); """)
