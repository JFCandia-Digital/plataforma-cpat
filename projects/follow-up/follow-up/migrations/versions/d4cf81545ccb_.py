"""empty message

Revision ID: d4cf81545ccb
Revises: 8302b7226e77
Create Date: 2026-06-10 09:29:36.904047

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'd4cf81545ccb'
down_revision = '8302b7226e77'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE OR REPLACE FUNCTION public.f_period_state_update(_period_id character varying, _oae_id character varying, _now character varying)
         RETURNS json
         LANGUAGE plpgsql
        AS $function$
        declare
            _inssql varchar := '';
            _period RECORD;
            _law RECORD;
            _oae RECORD;
            _state RECORD;
            _period_oae RECORD;
            _period_plan RECORD;
            _period_implementation RECORD;
            _period_state RECORD;
            _now_get varchar := '';
            _msg varchar := '';
            _result JSON;
            _stages JSONB;  
            _jsonb JSONB;
            _form JSONB;
            _plan JSONB;
            _implement JSONB;
            _option_plan varchar := '';
            /*
            select * from public.f_period_state_update(
                '96262887-6100-42ab-a443-3908c50d20b9',
                '390c9360-3ab4-4f5e-ae54-3cafe22f1a6e',
                '2026-05-21 12:25:30'
            )
            select * from public.f_period_state(
                'dc5cd80e-5938-4f9c-9234-b6a41abe1cbd',
                '390c9360-3ab4-4f5e-ae54-3cafe22f1a6e',
                'admin_institucional',
                '2026-05-21 12:25:30'
            )      
            */
        begin
            SET datestyle='ISO, DMY';

            select * from public.law where name = 'Sistema de Transformación Digital' into _law;

            select * from public.f_period_state(_law.id::text, _oae_id, 'admin_institucional', _now) into _result;

            _stages := _result->'stages';
            _form := _result->'form';
            _plan := _result->'plan';
            _implement := _result->'implement';


            /* Asignación de variable de etapa 2 según tipo de etapa */
            _option_plan := CASE 
                WHEN _stages->>'stg_plan_type' = 'form' THEN _plan->'form_close'
                 ELSE _plan->'stg_close'
            END;

            IF _form->>'form_state_id' <> '3' THEN
                /* Validación de etapas completadas */ 
                _msg := CASE 
                    WHEN _form->>'form_close' = 'false' THEN 'Cierre de Etapa 1'
                    WHEN _option_plan = 'false' THEN 'Cierre de Etapa 2'
                    WHEN _implement->>'form_close' = 'false' THEN 'Cierre Etapa 3 - Formulario'
                    WHEN _implement->>'stg_close' = 'false' THEN 'Cierre Etapa 3 - Implementación'
                    ELSE NULL
                END;
            
            
                IF _msg IS NOT NULL THEN
                    RETURN jsonb_build_object('code', 422, 'msg', _msg)::json;
                END IF;
            END IF;

            /* UPDATE para Etapa 1 - Form */
            select * from period_oae where period_id::text = _period_id and oae_id::text = _oae_id into _period_oae;
            CASE 
                WHEN  _period_oae.period_oae_state_id = 1 THEN         
                    UPDATE public.period_oae SET  period_oae_state_id=3, sent_at=_now::timestamp
                    WHERE period_id::text = _period_id and oae_id::text = _oae_id;

                WHEN  _period_oae.period_oae_state_id = 3 THEN
                    UPDATE public.period_oae SET  period_oae_state_id=1, sent_at=NULL
                    WHERE period_id::text = _period_id and oae_id::text = _oae_id;

                ELSE NULL;
            END CASE;
            select * from period_oae where period_id::text = _period_id and oae_id::text = _oae_id into _period_oae;
            
            /* UPDATE para Etapa 2 - Plan */
            select * from period_plan where period_id::text = _period_id and oae_id::text = _oae_id into _period_plan;
            CASE 
                WHEN  _period_plan.period_oae_state_id = 1 THEN         
                    UPDATE public.period_plan SET period_oae_state_id=3, sent_at=_now::timestamp 
                    WHERE period_id::text = _period_id and oae_id::text = _oae_id;

                WHEN  _period_plan.period_oae_state_id = 3 THEN
                    UPDATE public.period_plan SET period_oae_state_id=1, sent_at=NULL 
                    WHERE period_id::text = _period_id and oae_id::text = _oae_id;

                ELSE NULL;
            END CASE;
            select * from period_plan where period_id::text = _period_id and oae_id::text = _oae_id into _period_plan;

            /* UPDATE para Etapa 3 - Implementacion */
            select * from period_implementation where period_id::text = _period_id and oae_id::text = _oae_id into _period_implementation;
            CASE 
                WHEN  _period_implementation.period_oae_state_id = 1 THEN         
                    UPDATE public.period_implementation SET  period_oae_state_id=3, sent_at=_now::timestamp 
                    WHERE period_id::text = _period_id and oae_id::text = _oae_id;

                WHEN  _period_implementation.period_oae_state_id = 3 THEN
                    UPDATE public.period_implementation SET  period_oae_state_id=1, sent_at=NULL 
                    WHERE period_id::text = _period_id and oae_id::text = _oae_id;

                ELSE NULL;
            END CASE;
            select * from period_implementation where period_id::text = _period_id and oae_id::text = _oae_id into _period_implementation;

            /* retorno de la funcion */
            SELECT jsonb_build_object(
                'code', 200,
                'data', jsonb_build_array(
                    jsonb_build_object('code', 'E1', 'otf', _stages->'stg_form_otf', 'completed', _form->'form_close', 'period_oae_state_id', _period_oae.period_oae_state_id, 'type', 'form'),
                    jsonb_build_object('code', 'E2', 'otf', _stages->'stg_plan_otf', 'completed', _option_plan::bool, 'period_oae_state_id', _period_plan.period_oae_state_id, 'type', _stages->'stg_plan_type'),
                    jsonb_build_object('code', 'E3', 'otf', _stages->'stg_impl_otf', 'completed', _implement->'form_close', 'period_oae_state_id', _period_implementation.period_oae_state_id, 'type', 'form'),
                    jsonb_build_object('code', 'E3', 'otf', _stages->'stg_impl_otf', 'completed', _implement->'stg_close', 'period_oae_state_id', _period_implementation.period_oae_state_id, 'type', 'implement')
                )
            ) INTO _jsonb;

            return _jsonb::json;

        exception
        when others then
            _inssql = 'Server error detected in f_period_state_update: ' || SQLERRM || ';';
            raise notice '%', _inssql::text;
            RETURN jsonb_build_object('code', 500, 'msg', 'Error function f_period_state_update')::json;
        end;
        $function$;
        """)


def downgrade():
    pass
