"""empty message

Revision ID: 92b2ecf5806d
Revises: 889386ed4d2b
Create Date: 2026-03-11 16:49:25.371991

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '92b2ecf5806d'
down_revision = '889386ed4d2b'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE OR REPLACE FUNCTION plan.f_apply_prioritization(_oae_id uuid, _data jsonb)
         RETURNS integer
         LANGUAGE plpgsql
        AS $function$
            DECLARE
                _enabled_ids uuid[];
                _sub_id uuid;
                _lvl text;
                _initiative_id uuid;
                _initiative_oae_id uuid;
            BEGIN
                -- 1) Extraer subdimension_ids habilitados
                SELECT array_agg((elem->>'subdimension_id')::uuid)
                INTO _enabled_ids
                FROM jsonb_each(_data) AS j(key, val)
                CROSS JOIN LATERAL jsonb_array_elements(j.val) AS elem;

                -- 2) Despriorizar todas
                UPDATE plan.subdimensions_scores_oaes
                SET prioritized = FALSE
                WHERE oae_id = _oae_id;

                -- 3) Priorizar las que vienen en el JSON
                UPDATE plan.subdimensions_scores_oaes
                SET prioritized = TRUE
                WHERE oae_id = _oae_id
                  AND subdimension_id = ANY(_enabled_ids);

                -- 4) Eliminar iniciativas y milestones de las subdimensiones no priorizadas
                WITH initiatives_to_delete AS (
                    SELECT id
                    FROM plan.initiatives_oaes
                    WHERE oae_id = _oae_id
                      AND subdimension_id NOT IN (SELECT unnest(_enabled_ids))
                ),
                deleted_activities AS (
                    DELETE FROM plan.activities_milestones
                    WHERE initiative_oae_id IN (SELECT id FROM initiatives_to_delete)
                )
                DELETE FROM plan.initiatives_oaes
                WHERE id IN (SELECT id FROM initiatives_to_delete);

                -- 5) Insertar iniciativas y milestones si no existen
                FOR _sub_id, _lvl IN
                    SELECT (elem->>'subdimension_id')::uuid, elem->>'level'
                    FROM jsonb_each(_data) AS j(key, val)
                    CROSS JOIN LATERAL jsonb_array_elements(j.val) AS elem
                LOOP
                    -- Buscar iniciativas_catalogs según si viene o no level
                    FOR _initiative_id IN
                        SELECT ic.id
                        FROM plan.initiatives_catalogs ic
                        WHERE ic.subdimension_id = _sub_id
                          AND (
                              (_lvl IS NULL OR _lvl = '')
                              OR (ic.level = _lvl)
                          )
                    LOOP

                        -- Verificar si la initiative_oae ya existe
                        SELECT id INTO _initiative_oae_id
                        FROM plan.initiatives_oaes
                        WHERE oae_id = _oae_id
                          AND subdimension_id = _sub_id
                          AND initiative_id = _initiative_id;

                        -- Si no existe, insertar initiative_oae y luego los milestones
                        IF _initiative_oae_id IS NULL THEN
                            -- Insertar nueva initiative_oae
                            INSERT INTO plan.initiatives_oaes (
                                id, oae_id, subdimension_id, initiative_id,
                                label, name, gap, objetive,
                                process_indicator, impact_indicator,
                                created_at, update_at
                            )
                            SELECT
                                gen_random_uuid(), _oae_id, ic.subdimension_id, ic.id,
                                ic.label, ic.name, ic.gap, ic.objetive,
                                ic.process_indicator, ic.impact_indicator,
                                now(), now()
                            FROM plan.initiatives_catalogs ic
                            WHERE ic.id = _initiative_id
                            RETURNING id INTO _initiative_oae_id;

                            -- Insertar milestones asociados a esa initiative_oae recién creada
                            INSERT INTO plan.activities_milestones (
                                id, initiative_oae_id, label, name,
                                description, sequence, type_id,
                                predefined, parent_id, type_milestone, created_at, update_at
                            )
                            SELECT
                                gen_random_uuid(), _initiative_oae_id, ac.label, ac.name,
                                ac.description, ac.sequence, ac.type_id,
                                TRUE, ac.parent_id, ac.type_milestone, now(), now()
                            FROM plan.activities_catalogs ac
                            WHERE ac.initiative_id = _initiative_id;
                        END IF;

                    END LOOP;
                END LOOP;
                RETURN 200;
            EXCEPTION
                WHEN OTHERS THEN
                    RAISE WARNING 'Error en f_apply_prioritization: SQLSTATE %, %', SQLSTATE, SQLERRM;
                    RETURN 500;
            END;
            $function$
        ;
        """)

def downgrade():
    op.execute(""" DROP FUNCTION plan.f_apply_prioritization(uuid, jsonb); """)
