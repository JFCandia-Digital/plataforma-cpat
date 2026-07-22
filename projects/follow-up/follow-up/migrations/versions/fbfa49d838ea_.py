"""empty message

Revision ID: fbfa49d838ea
Revises: 0f6c8b001f23
Create Date: 2026-02-03 12:14:13.077257

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'fbfa49d838ea'
down_revision = '0f6c8b001f23'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE OR REPLACE FUNCTION public.f_upsert_oaes_from_codificador(p_data jsonb, p_now timestamp, p_total_records INT)
        RETURNS jsonb
        LANGUAGE plpgsql
        AS $function$
        DECLARE
            elem jsonb;
            v_total_errors int := 0;
            v_error_list jsonb := '[]'::jsonb;
            v_total_nulls int := 0;
            v_null_list jsonb := '[]'::jsonb;
            cod_oae_id int := NULL;
            cod_codigo_oae int;
            cod_codigo text;
            v_info_extra jsonb;
            v_grupo_institucion text;
            v_is_insert boolean;
        begin
            SET datestyle='ISO, DMY';
            FOR elem IN SELECT * FROM jsonb_array_elements(p_data)
            LOOP
                BEGIN
                    cod_oae_id := (elem->>'id')::int;
                    IF cod_oae_id IS NULL THEN
                        v_total_nulls := v_total_nulls + 1;
                        v_null_list := v_null_list || jsonb_build_object(
                            'codigo', elem->>'codigo',
                            'descripcion', elem->>'descripcion'
                         );
                        CONTINUE; 
                    END IF;
                    cod_codigo_oae := (elem->>'codigo_oae')::int;
                    cod_codigo := elem->>'codigo';
                    v_info_extra := (elem->>'info_extra')::jsonb;
                    v_grupo_institucion := v_info_extra->>'grupo_clasif_oae';
                    INSERT INTO public.oae (
                        id, codigo_oae, codigo, descripcion, fecha_inicio, fecha_fin, 
                        info_extra, padre, id_codigo_padre_jerarquico, fecha_cambio, 
                        identificador, vigente, id_codificacion, secuencia, grupo_institucion, active, created_at, update_at, deleted_at
                    )
                    VALUES (
                        gen_random_uuid(),
                        cod_oae_id,
                        cod_codigo,
                        elem->>'descripcion',
                        elem->>'fecha_inicio',
                        elem->>'fecha_fin',
                        v_info_extra,
                        (elem->>'padre')::int,
                        (elem->>'id_codigo_padre_jerarquico')::int,
                        elem->>'fecha_cambio',
                        elem->>'identificador',
                        (elem->>'vigente')::boolean,
                        (elem->>'id_codificacion')::int,
                        (elem->>'secuencia')::int,
                        v_grupo_institucion,
                        CASE WHEN (elem->>'vigente')::boolean IS FALSE THEN False ELSE True END,
                        p_now,
                        p_now,
                        CASE WHEN (elem->>'vigente')::boolean IS FALSE THEN p_now ELSE NULL END
                    )
                    ON CONFLICT (codigo_oae) 
                    DO UPDATE SET 
                        vigente    = EXCLUDED.vigente,
                        update_at  = p_now,
                        deleted_at = CASE 
                            WHEN EXCLUDED.vigente IS TRUE THEN NULL 
                            ELSE COALESCE(oae.deleted_at, p_now) 
                        END,      
                        active = EXCLUDED.vigente IS TRUE,
                        codigo = EXCLUDED.codigo,
                        descripcion = EXCLUDED.descripcion,
                        fecha_inicio = EXCLUDED.fecha_inicio,
                        fecha_fin = EXCLUDED.fecha_fin,
                        info_extra = EXCLUDED.info_extra,
                        padre = EXCLUDED.padre,
                        id_codigo_padre_jerarquico = EXCLUDED.id_codigo_padre_jerarquico,
                        fecha_cambio = EXCLUDED.fecha_cambio,
                        identificador = EXCLUDED.identificador,
                        id_codificacion = EXCLUDED.id_codificacion,
                        secuencia = EXCLUDED.secuencia,
                        grupo_institucion = EXCLUDED.grupo_institucion
                    RETURNING (xmax = 0) INTO v_is_insert;

                EXCEPTION WHEN OTHERS THEN
                    v_total_errors := v_total_errors + 1;
                    v_error_list := v_error_list || jsonb_build_object(
                        'oae_id', cod_oae_id,
                        'act_codigo', cod_codigo,
                        'act_codigo_oae', cod_codigo_oae,
                        'status', 'error',
                        'error_message', SQLERRM
                    );
                END;
            END LOOP;
            RETURN jsonb_build_object(
                'code', CASE WHEN v_total_errors = 0 THEN 200 ELSE 500 END, 
                'estado', CASE WHEN v_total_errors = 0 THEN 'success' ELSE 'Error' END,
                'cantidad_registros_con_errores', v_total_errors,
                'registros_con_errores', v_error_list,
                'cantidad_codificador_id_null', v_total_nulls,
                'registros_codificador_con_id_null', v_null_list,
                'cantidad_registros_totales_codificador', p_total_records
            );
        END;
        $function$;
        """)


def downgrade():
    op.execute(""" DROP FUNCTION public.f_upsert_oaes_from_codificador(jsonb, timestamp, int4) """)
