"""optimiza f_chequeo_digital

Reemplaza cpat.f_chequeo_digital por una versión sin la llamada a f_nomina_diagnostico,
sin cursores ni SQL dinámico: lee las respuestas del procedimiento en una sola pasada,
evalúa interoperabilidad con EXISTS y hace un único UPDATE. Mismos códigos de retorno
(200 / 404 / 500) y el mismo valor de digital; se validó contra la original sobre todos
los procedimientos de la base local. La original queda en public.f_chequeo_digital_res.

Revision ID: b466270e1dd9
Revises: adc7de565102
Create Date: 2026-11-05 20:09:30.247970

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "b466270e1dd9"
down_revision = "adc7de565102"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
CREATE OR REPLACE FUNCTION public.f_chequeo_digital_res(_id_procedimiento integer)
 RETURNS integer
 LANGUAGE plpgsql
AS $function$
declare
    _procedimiento RECORD;
    _documento RECORD;
 
    _inssql varchar := '';
    _itsql varchar := '';
     
    _es_digital boolean :=false;
    _nivel boolean :=false;
    _autenticacion boolean :=false;
    _notificacion boolean :=false;
    _interop boolean :=false;
    _doc_digital boolean :=false;
    _expediente boolean :=false;
    _inicio_solicitud boolean :=false;
     
    _interop43 boolean :=false;
    _interop91 boolean :=false;
    _interop95 boolean :=false;
   
    _notificacion37 boolean :=false;
    _notificacion73 boolean :=false;
    _notificacion74 boolean :=false;
   
    _total_documentos integer := 0;
    _total_documentos_cumple integer := 0;
    _count_procedimiento integer := 0;
    
    cursor1 refcursor;
    cursor3 refcursor;
    
    /* Ejemplo de como invocar la función */
    -- select * from cpat.f_chequeo_digital(35330)
begin
    SET datestyle='ISO, DMY';
    --raise notice 'id_procedimeinto: %', _id_procedimiento;
 
    select count(1) from cpat.procedimiento_administrativo where id = _id_procedimiento into _count_procedimiento;
 
    --raise notice 'procedimiento: %', _procedimiento;

    if _count_procedimiento > 0 then
 
        select * from cpat.f_nomina_diagnostico(array['', '',''|| _id_procedimiento ||'']) into _procedimiento;


        --raise notice 'PROCEDIMIENTO: %',_procedimiento;

        if (_procedimiento.tipo_registro_id = 'TR') then

            -- 23   Nivel de digitalización
            if (_procedimiento.nivel_digitalizacion_id = 88) then
                -- 88   Nivel 5
                _nivel = true;
                _notificacion = true; 
                _interop = true;
                _autenticacion = true; 
                _expediente = true;
                _doc_digital = true;
                _inicio_solicitud = true;
            end if;

        else
            --raise notice 'Es registro PA: PT, PA';
             /****
             * 
             *  Validación para Nivel de Digitalización 
             *
             ***/
            -- 23   Nivel de digitalización
            if (_procedimiento.nivel_digitalizacion_id = 88) then
                -- 88   Nivel 5
                _nivel = true;
                --raise notice 'ES NIVEL 5 ';
            end if;
            /****
             * 
             *  Validación para Autenticación 
             *
             ***/
             if (_procedimiento.tipo_registro_id = 'PT') then
                --raise notice 'Pregunta autenticacion para PT : %',_procedimiento.tipo_registro_id; id_pregunta
                -- select * from cpat.f_nomina_diagnostico(array['', '','105'])
                -- 118  Utiliza ClaveÚnica
                -- 119  Utiliza Clave Tributaria
                -- 769  Utiliza un mecanismo de autenticación propio aprobado por SGD
                -- 770  No se requiere autenticar digitalmente al usuario 
                if  (_procedimiento.autenticacion_claveunica_id = 118) or 
                    (_procedimiento.autenticacion_clave_tributaria_id = 119) or 
                    (_procedimiento.autenticacion_mecanismo_propio_aprobado_id = 769) or 
                    (_procedimiento.autenticacion_no_requiere_id = 770) 
                then
                    --raise notice 'Cumple Autenticación ';    
                    _autenticacion = true;
                end if;
            else
                _autenticacion = true;
            end if;
            /****
             * 
             *  Validación para Notificaciones 
             *
             ***/
            -- 35 Notificación(es) practicada(s)
            -- 127 No
            if _procedimiento.notificaciones_id = 127 then
                _notificacion = true;
            end if;
            -- 126  Sí
            if _procedimiento.notificaciones_id = 126 then

                --128   Etapa de inicio (Se evalua etapa de inicio)
                if _procedimiento.etapa_inicio_id = 128 then
                    -- 131  Sólo por medio físicos
                    -- 132  Sólo por medios electrónicos.
                    -- 133  Ambos medios
                    /* if _procedimiento.medio_iniciacion_id in (132,133) then
                        _notificacion37 := true;
                    end if; */
                    if ((select count(1) from cpat.procedimientos_integraciones pi where pi.id_alternativa = '128' and pi.id_procedimiento = _id_procedimiento) > 0) THEN
                        _notificacion37 := true;
                    end if;
                else
                    -- No notifica en la etapa, cumple automaticamente
                    _notificacion37 := true;
                end if;

                --129   Etapa de instrucción (Se evalua etapa de instrucción)
                if _procedimiento.etapa_instruccion_id = 129 then
                    -- 201  Sólo por medio físicos
                    -- 203  Solo por medios eléctronicos
                    -- 205  Ambos medios
                    /* if _procedimiento.medio_instruccion_id in (203,205) then
                        _notificacion73 := true;
                    end if; */
                    if ((select count(1) from cpat.procedimientos_integraciones pi where pi.id_alternativa = '129' and pi.id_procedimiento = _id_procedimiento) > 0) THEN
                        _notificacion73 := true;
                    end if;
                else
                    -- No notifica en la etapa, cumple automaticamente
                    _notificacion73 := true;
                end if;
                --130   Etapa de finalización (Se evalua etapa de finalización)
                if _procedimiento.etapa_finalizacion_id = 130 then
                    -- 202  Solo por medios físicos 
                    -- 204  Solo por medios eléctronicos
                    -- 206  Ambos medios
                    /* if _procedimiento.medio_finalizacion_id in (204,206) then
                        _notificacion74 := true;
                    end if; */
                    if ((select count(1) from cpat.procedimientos_integraciones pi where pi.id_alternativa = '130' and pi.id_procedimiento = _id_procedimiento) > 0) THEN
                        _notificacion74 := true;
                    end if;
                else
                    -- No notifica en la etapa, cumple automaticamente
                    _notificacion74 := true;
                end if;
                -- Se evaluan las 3 etapas en conjunto
                if (_notificacion37 = true) and (_notificacion73 = true) and (_notificacion74 = true) then
                    _notificacion = true;
                end if;
            end if;

            /****
             * 
             *  Validación para Tipo de Expediente 
             *
             ***/
             -- 28  Tipo de expediente
            if _procedimiento.tipo_expediente_id = 103 and _procedimiento.acceso_expediente_id = 164 then
                -- 103  Expediente electrónico
                -- 164  Sí, los(as) interesados(as) tienen acceso al expediente electrónico
                --raise notice 'El pa cumple con Tipo d eexpediente y acceso al expediente';
                --_expediente = true;
                if  (_procedimiento.exp_elect_digi_doc_id = 763) and 
                    (_procedimiento.exp_elect_repo_doc_id = 764) and 
                    (_procedimiento.exp_elect_meta_doc_id = 765) and
                    (_procedimiento.exp_elect_meta_exp_id = 766) and
                    (_procedimiento.exp_elect_gestor_exp_id = 767) and
                    (_procedimiento.exp_elect_traza_exp_id = 768)
                then
                    --raise notice 'Cumple expediente';    
                    _expediente = true;
                end if;
            end if;

            /****
            *   Validación para Interop 
            * -- 42 Dato, documentos(certificados) y/o expedientes en poder de otros órganos de la Administración del Estado
            ***/
            --142  No
            if _procedimiento.datos_documentos_en_oae_id = 142 then
                _interop = true;
            end if;
            if _procedimiento.datos_documentos_en_oae_id = 140 then
                _itsql = 'select 
                    r.id_procedimiento as id_registro, r.indice, r.id_pregunta, id_alternativa,
                    (select r1.id_alternativa from cpat.respuestas r1  where r1.id_pregunta  = 42 and r.id_procedimiento = r1.id_procedimiento  order by fecha_creacion desc limit 1) as datos_id,
                    (select r2.id_alternativa from cpat.respuestas r2 where r2.id_pregunta  = 43 and r.id_procedimiento = r2.id_procedimiento  and r.indice = r2.indice  order by fecha_creacion desc limit 1) as medios_id,
                    (select r10.id_alternativa from cpat.respuestas r10 where r10.id_pregunta = 91 and r.id_procedimiento = r10.id_procedimiento and r.indice = r10.indice order by fecha_creacion desc limit 1) as medio_interop_id,
                    (select split_part(r14.texto_libre,''||'',1) from cpat.respuestas r14 where r14.id_pregunta = 95 and r.id_procedimiento = r14.id_procedimiento and r.indice = r14.indice order by fecha_creacion desc limit 1) as servicio_web_text 
                from cpat.respuestas r 
                left join cpat.procedimiento_administrativo pa on r.id_procedimiento = pa.id
                left join cpat.instituciones ic on pa.id_institucion = ic.id 
                where 
                    (select r1.id_alternativa from cpat.respuestas r1  where r1.id_pregunta  = 42 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) = 140
                    and pa.activo = true  
                    and r.id_procedimiento = ' || _procedimiento.id_registro ||'
                    and r.id_pregunta in (43)
                group by r.id_procedimiento, r.indice, r.id_pregunta, id_alternativa order by r.id_procedimiento, r.indice;';

                --RAISE NOTICE 'sql: %', _itsql;

                _total_documentos := 0;
                _total_documentos_cumple := 0;  

                open cursor3 for execute _itsql;
                fetch cursor3 into _documento;
                while found loop

                    _interop43 := false;
                    _interop91 := false;
                    _interop95 := false;
                    _total_documentos = (_total_documentos + 1);

                    --raise notice '_documento %', _documento;
                    -- 43   Medio utilizado para obtener el dato, documento (certificado) y/o expediente
                    if (_documento.id_pregunta = 43) and (_documento.id_alternativa = 145) then
                        -- 145  Hay interoperabilidad electrónica con la institución
                        _interop43 := true;
                        --raise notice 'entro 43';
                    end if;
                
                    -- 91   Indique medio utilizado para interoperar electrónicamente
                    if _documento.medio_interop_id = 213 then
                        -- 213  Utiliza Pisee
                        _interop91 := true;
                        --raise notice 'entro 91';
                    end if;
                
                    -- 95   Seleccione el servicio web que consume a través de la PISEE
                    if length(_documento.servicio_web_text) > 3 then
                        _interop95 := true;
                        --raise notice 'entro 95';
                    end if;
                
                    if (_interop43 = true) and (_interop91 = true) and (_interop95 = true) then
                        _total_documentos_cumple := (_total_documentos_cumple + 1);
                    end if;

                fetch cursor3 into _documento;
                end loop;
                close cursor3;

                if (_total_documentos = _total_documentos_cumple) then
                    --raise notice 'Cumple Interop: %', _procedimiento.id_registro;
                    _interop = true;
                end if; 

            end if;
    
            /****
             * 
             *  Validación DocDigital 
             * -- 101   Medio utilizado para enviar comunicaciones oficiales entre órganos de la Administración del Estado
             ***/
            -- 246  Sí, realiza envíos por medio de la plataforma Doc Digital y/o se encuentra integrado a ella
            -- 248  Sí, realiza envíos por medios electrónicos propios y DOC Digital
            -- 250  No considera comunicaciones oficiales
            if _procedimiento.medio_comunicaciones_oficiales_oae_id IN (246,248,250) then
                --raise notice 'El pa cumple con DocDigital';
                _doc_digital = true;
            end if;
       

            /****
             * 
             *  107 Inicio de solicitud 
             *  -- 107  Inicio de solicitud
             ***/
            -- 290   El inicio de la solicitud se realiza por medios electrónicos
			-- 761	No aplica porque no considera ingreso de solicitudes
            if _procedimiento.ingreso_solicitud_id IN (290,761) then
                --raise notice 'El pa cumple con Inicio de solicitud';
                _inicio_solicitud = true;
            end if;
 
        end if;
            
        --raise notice '_nivel %',_nivel;
        --raise notice '_notificacion %',_notificacion;
        --raise notice '_interop %',_interop;
        --raise notice '_autenticacion %',_autenticacion;
        --raise notice '_expediente %',_expediente;
        --raise notice '_doc_digital %',_doc_digital;
        --raise notice '_inicio_solicitud %',_inicio_solicitud;
    
        if 
            (_nivel = true) and 
            (_notificacion = true) and  
            (_interop = true) and 
            (_autenticacion = true) and 
            (_expediente = true) and 
            (_doc_digital = true) and 
            (_inicio_solicitud = true) 
        then
            --raise notice 'REGISTRO DIGITAL';
            _es_digital = true;
        end if;
        --raise notice 'El procedimiento es digital?: %', _es_digital;
        --raise notice 'proc:: %', _procedimiento;
        --raise notice 'id_registro: %', _procedimiento.id_registro;

        UPDATE cpat.procedimiento_administrativo SET digital=_es_digital WHERE id=_procedimiento.id_registro;

        return 200;
    else
        return 404;
    end if;

exception
    WHEN NO_DATA_FOUND THEN
        RAISE NOTICE 'Error: No se encontraron datos para el procedimiento ID %.', _id_procedimiento;
        RETURN 404; -- O el código de error que prefieras
    WHEN TOO_MANY_ROWS THEN
        RAISE NOTICE 'Error: Se encontró más de un registro para el procedimiento ID % en f_nomina_diagnostico.', _id_procedimiento;
        RETURN 500;
    WHEN OTHERS THEN
        -- Captura cualquier otro error no especificado
        RAISE NOTICE 'Error inesperado en cpat.f_chequeo_digital para ID %: SQLSTATE % - %', _id_procedimiento, SQLSTATE, SQLERRM;
        RETURN 500;
END;
$function$; 
    """)

    op.execute("""
CREATE OR REPLACE FUNCTION cpat.f_chequeo_digital(_id_procedimiento integer)
 RETURNS integer
 LANGUAGE plpgsql
AS $function$
    /* Ejemplo: select cpat.f_chequeo_digital(35330); */
    -- Recalcula procedimiento_administrativo.digital para un procedimiento.
    -- 200 = evaluado (solo se actualizan los activos y no eliminados) | 404 = no existe | 500 = error
begin
    if not exists (select 1 from cpat.procedimiento_administrativo where id = _id_procedimiento) then
        return 404;
    end if;

    with r as (
        -- una sola pasada por las respuestas del procedimiento
        select
            max(id_alternativa) filter (where id_pregunta = 23)  as p23,   -- nivel de digitalización
            max(id_alternativa) filter (where id_pregunta = 28)  as p28,   -- tipo de expediente
            max(id_alternativa) filter (where id_pregunta = 29)  as p29,   -- acceso al expediente electrónico
            max(id_alternativa) filter (where id_pregunta = 35)  as p35,   -- notificaciones practicadas
            max(id_alternativa) filter (where id_pregunta = 42)  as p42,   -- datos/documentos en poder de otros OAE
            max(id_alternativa) filter (where id_pregunta = 101) as p101,  -- comunicaciones oficiales entre OAE
            max(id_alternativa) filter (where id_pregunta = 107) as p107,  -- ingreso de solicitud
            -- 33: ClaveÚnica, Clave Tributaria, mecanismo propio aprobado por SGD o no requiere autenticar
            coalesce(bool_or(id_pregunta = 33 and id_alternativa in (118, 119, 769, 770)), false) as autentica,
            -- 36: etapas en que se notifica (inicio, instrucción, finalización)
            coalesce(bool_or(id_pregunta = 36 and id_alternativa = 128), false) as notifica_inicio,
            coalesce(bool_or(id_pregunta = 36 and id_alternativa = 129), false) as notifica_instruccion,
            coalesce(bool_or(id_pregunta = 36 and id_alternativa = 130), false) as notifica_finalizacion,
            -- 110: las seis características del expediente electrónico (763 a 768)
            count(distinct id_alternativa) filter (where id_pregunta = 110
                                                     and id_alternativa between 763 and 768) = 6 as expediente_completo
        from cpat.respuestas
        where id_procedimiento = _id_procedimiento
          and id_pregunta in (23, 28, 29, 33, 35, 36, 42, 101, 107, 110)
    ), integ as (
        -- integraciones con el notificador por etapa
        select
            coalesce(bool_or(id_alternativa = '128'), false) as inicio,
            coalesce(bool_or(id_alternativa = '129'), false) as instruccion,
            coalesce(bool_or(id_alternativa = '130'), false) as finalizacion
        from cpat.procedimientos_integraciones
        where id_procedimiento = _id_procedimiento
    ), interop as (
        -- algún dato (pregunta 43) que no interopera por PISEE (145 + 91 = 213 + servicio web en 95)
        select exists (
            select 1
            from cpat.respuestas q43
            where q43.id_procedimiento = _id_procedimiento
              and q43.id_pregunta = 43
              and not (
                    q43.id_alternativa = 145
                and exists (select 1 from cpat.respuestas q91
                             where q91.id_procedimiento = q43.id_procedimiento
                               and q91.id_pregunta = 91
                               and q91.indice = q43.indice
                               and q91.id_alternativa = 213)
                and exists (select 1 from cpat.respuestas q95
                             where q95.id_procedimiento = q43.id_procedimiento
                               and q95.id_pregunta = 95
                               and q95.indice = q43.indice
                               and length(split_part(q95.texto_libre, '||', 1)) > 3)
              )
        ) as falla
    )
    update cpat.procedimiento_administrativo pa
       set digital = case
            when pa.tipo_procedimiento = 'TR' then coalesce(r.p23 = 88, false)
            else
                -- nivel 5
                coalesce(r.p23 = 88, false)
                -- autenticación (solo se exige a PT)
                and (pa.tipo_procedimiento is distinct from 'PT' or r.autentica)
                -- notificaciones: no notifica, o cada etapa en que notifica está integrada
                and coalesce(r.p35 = 127
                          or (r.p35 = 126
                              and (not r.notifica_inicio or i.inicio)
                              and (not r.notifica_instruccion or i.instruccion)
                              and (not r.notifica_finalizacion or i.finalizacion)), false)
                -- expediente electrónico con acceso de los interesados
                and coalesce(r.p28 = 103 and r.p29 = 164 and r.expediente_completo, false)
                -- interoperabilidad: no usa datos de otros OAE, o todos se obtienen por PISEE
                and coalesce(r.p42 = 142 or (r.p42 = 140 and not f.falla), false)
                -- DocDigital
                and coalesce(r.p101 in (246, 248, 250), false)
                -- inicio de solicitud electrónico o no aplica
                and coalesce(r.p107 in (290, 761), false)
       end
      from r, integ i, interop f
     where pa.id = _id_procedimiento
       and pa.activo = true
       and pa.estado not in ('Eliminado');

    return 200;
exception
    when others then
        raise notice 'Error inesperado en cpat.f_chequeo_digital para ID %: SQLSTATE % - %', _id_procedimiento, SQLSTATE, SQLERRM;
        return 500;
end;
$function$;
    """)


def downgrade():
    op.execute("""DROP FUNCTION public.f_chequeo_digital_res(int4);""")
    op.execute("""
CREATE OR REPLACE FUNCTION cpat.f_chequeo_digital(_id_procedimiento integer)
 RETURNS integer
 LANGUAGE plpgsql
AS $function$
declare
    _procedimiento RECORD;
    _documento RECORD;
 
    _inssql varchar := '';
    _itsql varchar := '';
     
    _es_digital boolean :=false;
    _nivel boolean :=false;
    _autenticacion boolean :=false;
    _notificacion boolean :=false;
    _interop boolean :=false;
    _doc_digital boolean :=false;
    _expediente boolean :=false;
    _inicio_solicitud boolean :=false;
     
    _interop43 boolean :=false;
    _interop91 boolean :=false;
    _interop95 boolean :=false;
   
    _notificacion37 boolean :=false;
    _notificacion73 boolean :=false;
    _notificacion74 boolean :=false;
   
    _total_documentos integer := 0;
    _total_documentos_cumple integer := 0;
    _count_procedimiento integer := 0;
    
    cursor1 refcursor;
    cursor3 refcursor;
    
    /* Ejemplo de como invocar la función */
    -- select * from cpat.f_chequeo_digital(35330)
begin
    SET datestyle='ISO, DMY';
    --raise notice 'id_procedimeinto: %', _id_procedimiento;
 
    select count(1) from cpat.procedimiento_administrativo where id = _id_procedimiento into _count_procedimiento;
 
    --raise notice 'procedimiento: %', _procedimiento;

    if _count_procedimiento > 0 then
 
        select * from cpat.f_nomina_diagnostico(array['', '',''|| _id_procedimiento ||'']) into _procedimiento;


        --raise notice 'PROCEDIMIENTO: %',_procedimiento;

        if (_procedimiento.tipo_registro_id = 'TR') then

            -- 23   Nivel de digitalización
            if (_procedimiento.nivel_digitalizacion_id = 88) then
                -- 88   Nivel 5
                _nivel = true;
                _notificacion = true; 
                _interop = true;
                _autenticacion = true; 
                _expediente = true;
                _doc_digital = true;
                _inicio_solicitud = true;
            end if;

        else
            --raise notice 'Es registro PA: PT, PA';
             /****
             * 
             *  Validación para Nivel de Digitalización 
             *
             ***/
            -- 23   Nivel de digitalización
            if (_procedimiento.nivel_digitalizacion_id = 88) then
                -- 88   Nivel 5
                _nivel = true;
                --raise notice 'ES NIVEL 5 ';
            end if;
            /****
             * 
             *  Validación para Autenticación 
             *
             ***/
             if (_procedimiento.tipo_registro_id = 'PT') then
                --raise notice 'Pregunta autenticacion para PT : %',_procedimiento.tipo_registro_id; id_pregunta
                -- select * from cpat.f_nomina_diagnostico(array['', '','105'])
                -- 118  Utiliza ClaveÚnica
                -- 119  Utiliza Clave Tributaria
                -- 769  Utiliza un mecanismo de autenticación propio aprobado por SGD
                -- 770  No se requiere autenticar digitalmente al usuario 
                if  (_procedimiento.autenticacion_claveunica_id = 118) or 
                    (_procedimiento.autenticacion_clave_tributaria_id = 119) or 
                    (_procedimiento.autenticacion_mecanismo_propio_aprobado_id = 769) or 
                    (_procedimiento.autenticacion_no_requiere_id = 770) 
                then
                    --raise notice 'Cumple Autenticación ';    
                    _autenticacion = true;
                end if;
            else
                _autenticacion = true;
            end if;
            /****
             * 
             *  Validación para Notificaciones 
             *
             ***/
            -- 35 Notificación(es) practicada(s)
            -- 127 No
            if _procedimiento.notificaciones_id = 127 then
                _notificacion = true;
            end if;
            -- 126  Sí
            if _procedimiento.notificaciones_id = 126 then

                --128   Etapa de inicio (Se evalua etapa de inicio)
                if _procedimiento.etapa_inicio_id = 128 then
                    -- 131  Sólo por medio físicos
                    -- 132  Sólo por medios electrónicos.
                    -- 133  Ambos medios
                    /* if _procedimiento.medio_iniciacion_id in (132,133) then
                        _notificacion37 := true;
                    end if; */
                    if ((select count(1) from cpat.procedimientos_integraciones pi where pi.id_alternativa = '128' and pi.id_procedimiento = _id_procedimiento) > 0) THEN
                        _notificacion37 := true;
                    end if;
                else
                    -- No notifica en la etapa, cumple automaticamente
                    _notificacion37 := true;
                end if;

                --129   Etapa de instrucción (Se evalua etapa de instrucción)
                if _procedimiento.etapa_instruccion_id = 129 then
                    -- 201  Sólo por medio físicos
                    -- 203  Solo por medios eléctronicos
                    -- 205  Ambos medios
                    /* if _procedimiento.medio_instruccion_id in (203,205) then
                        _notificacion73 := true;
                    end if; */
                    if ((select count(1) from cpat.procedimientos_integraciones pi where pi.id_alternativa = '129' and pi.id_procedimiento = _id_procedimiento) > 0) THEN
                        _notificacion73 := true;
                    end if;
                else
                    -- No notifica en la etapa, cumple automaticamente
                    _notificacion73 := true;
                end if;
                --130   Etapa de finalización (Se evalua etapa de finalización)
                if _procedimiento.etapa_finalizacion_id = 130 then
                    -- 202  Solo por medios físicos 
                    -- 204  Solo por medios eléctronicos
                    -- 206  Ambos medios
                    /* if _procedimiento.medio_finalizacion_id in (204,206) then
                        _notificacion74 := true;
                    end if; */
                    if ((select count(1) from cpat.procedimientos_integraciones pi where pi.id_alternativa = '130' and pi.id_procedimiento = _id_procedimiento) > 0) THEN
                        _notificacion74 := true;
                    end if;
                else
                    -- No notifica en la etapa, cumple automaticamente
                    _notificacion74 := true;
                end if;
                -- Se evaluan las 3 etapas en conjunto
                if (_notificacion37 = true) and (_notificacion73 = true) and (_notificacion74 = true) then
                    _notificacion = true;
                end if;
            end if;

            /****
             * 
             *  Validación para Tipo de Expediente 
             *
             ***/
             -- 28  Tipo de expediente
            if _procedimiento.tipo_expediente_id = 103 and _procedimiento.acceso_expediente_id = 164 then
                -- 103  Expediente electrónico
                -- 164  Sí, los(as) interesados(as) tienen acceso al expediente electrónico
                --raise notice 'El pa cumple con Tipo d eexpediente y acceso al expediente';
                --_expediente = true;
                if  (_procedimiento.exp_elect_digi_doc_id = 763) and 
                    (_procedimiento.exp_elect_repo_doc_id = 764) and 
                    (_procedimiento.exp_elect_meta_doc_id = 765) and
                    (_procedimiento.exp_elect_meta_exp_id = 766) and
                    (_procedimiento.exp_elect_gestor_exp_id = 767) and
                    (_procedimiento.exp_elect_traza_exp_id = 768)
                then
                    --raise notice 'Cumple expediente';    
                    _expediente = true;
                end if;
            end if;

            /****
            *   Validación para Interop 
            * -- 42 Dato, documentos(certificados) y/o expedientes en poder de otros órganos de la Administración del Estado
            ***/
            --142  No
            if _procedimiento.datos_documentos_en_oae_id = 142 then
                _interop = true;
            end if;
            if _procedimiento.datos_documentos_en_oae_id = 140 then
                _itsql = 'select 
                    r.id_procedimiento as id_registro, r.indice, r.id_pregunta, id_alternativa,
                    (select r1.id_alternativa from cpat.respuestas r1  where r1.id_pregunta  = 42 and r.id_procedimiento = r1.id_procedimiento  order by fecha_creacion desc limit 1) as datos_id,
                    (select r2.id_alternativa from cpat.respuestas r2 where r2.id_pregunta  = 43 and r.id_procedimiento = r2.id_procedimiento  and r.indice = r2.indice  order by fecha_creacion desc limit 1) as medios_id,
                    (select r10.id_alternativa from cpat.respuestas r10 where r10.id_pregunta = 91 and r.id_procedimiento = r10.id_procedimiento and r.indice = r10.indice order by fecha_creacion desc limit 1) as medio_interop_id,
                    (select split_part(r14.texto_libre,''||'',1) from cpat.respuestas r14 where r14.id_pregunta = 95 and r.id_procedimiento = r14.id_procedimiento and r.indice = r14.indice order by fecha_creacion desc limit 1) as servicio_web_text 
                from cpat.respuestas r 
                left join cpat.procedimiento_administrativo pa on r.id_procedimiento = pa.id
                left join cpat.instituciones ic on pa.id_institucion = ic.id 
                where 
                    (select r1.id_alternativa from cpat.respuestas r1  where r1.id_pregunta  = 42 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) = 140
                    and pa.activo = true  
                    and r.id_procedimiento = ' || _procedimiento.id_registro ||'
                    and r.id_pregunta in (43)
                group by r.id_procedimiento, r.indice, r.id_pregunta, id_alternativa order by r.id_procedimiento, r.indice;';

                --RAISE NOTICE 'sql: %', _itsql;

                _total_documentos := 0;
                _total_documentos_cumple := 0;  

                open cursor3 for execute _itsql;
                fetch cursor3 into _documento;
                while found loop

                    _interop43 := false;
                    _interop91 := false;
                    _interop95 := false;
                    _total_documentos = (_total_documentos + 1);

                    --raise notice '_documento %', _documento;
                    -- 43   Medio utilizado para obtener el dato, documento (certificado) y/o expediente
                    if (_documento.id_pregunta = 43) and (_documento.id_alternativa = 145) then
                        -- 145  Hay interoperabilidad electrónica con la institución
                        _interop43 := true;
                        --raise notice 'entro 43';
                    end if;
                
                    -- 91   Indique medio utilizado para interoperar electrónicamente
                    if _documento.medio_interop_id = 213 then
                        -- 213  Utiliza Pisee
                        _interop91 := true;
                        --raise notice 'entro 91';
                    end if;
                
                    -- 95   Seleccione el servicio web que consume a través de la PISEE
                    if length(_documento.servicio_web_text) > 3 then
                        _interop95 := true;
                        --raise notice 'entro 95';
                    end if;
                
                    if (_interop43 = true) and (_interop91 = true) and (_interop95 = true) then
                        _total_documentos_cumple := (_total_documentos_cumple + 1);
                    end if;

                fetch cursor3 into _documento;
                end loop;
                close cursor3;

                if (_total_documentos = _total_documentos_cumple) then
                    --raise notice 'Cumple Interop: %', _procedimiento.id_registro;
                    _interop = true;
                end if; 

            end if;
    
            /****
             * 
             *  Validación DocDigital 
             * -- 101   Medio utilizado para enviar comunicaciones oficiales entre órganos de la Administración del Estado
             ***/
            -- 246  Sí, realiza envíos por medio de la plataforma Doc Digital y/o se encuentra integrado a ella
            -- 248  Sí, realiza envíos por medios electrónicos propios y DOC Digital
            -- 250  No considera comunicaciones oficiales
            if _procedimiento.medio_comunicaciones_oficiales_oae_id IN (246,248,250) then
                --raise notice 'El pa cumple con DocDigital';
                _doc_digital = true;
            end if;
       

            /****
             * 
             *  107 Inicio de solicitud 
             *  -- 107  Inicio de solicitud
             ***/
            -- 290   El inicio de la solicitud se realiza por medios electrónicos
			-- 761	No aplica porque no considera ingreso de solicitudes
            if _procedimiento.ingreso_solicitud_id IN (290,761) then
                --raise notice 'El pa cumple con Inicio de solicitud';
                _inicio_solicitud = true;
            end if;
 
        end if;
            
        --raise notice '_nivel %',_nivel;
        --raise notice '_notificacion %',_notificacion;
        --raise notice '_interop %',_interop;
        --raise notice '_autenticacion %',_autenticacion;
        --raise notice '_expediente %',_expediente;
        --raise notice '_doc_digital %',_doc_digital;
        --raise notice '_inicio_solicitud %',_inicio_solicitud;
    
        if 
            (_nivel = true) and 
            (_notificacion = true) and  
            (_interop = true) and 
            (_autenticacion = true) and 
            (_expediente = true) and 
            (_doc_digital = true) and 
            (_inicio_solicitud = true) 
        then
            --raise notice 'REGISTRO DIGITAL';
            _es_digital = true;
        end if;
        --raise notice 'El procedimiento es digital?: %', _es_digital;
        --raise notice 'proc:: %', _procedimiento;
        --raise notice 'id_registro: %', _procedimiento.id_registro;

        UPDATE cpat.procedimiento_administrativo SET digital=_es_digital WHERE id=_procedimiento.id_registro;

        return 200;
    else
        return 404;
    end if;

exception
    WHEN NO_DATA_FOUND THEN
        RAISE NOTICE 'Error: No se encontraron datos para el procedimiento ID %.', _id_procedimiento;
        RETURN 404; -- O el código de error que prefieras
    WHEN TOO_MANY_ROWS THEN
        RAISE NOTICE 'Error: Se encontró más de un registro para el procedimiento ID % en f_nomina_diagnostico.', _id_procedimiento;
        RETURN 500;
    WHEN OTHERS THEN
        -- Captura cualquier otro error no especificado
        RAISE NOTICE 'Error inesperado en cpat.f_chequeo_digital para ID %: SQLSTATE % - %', _id_procedimiento, SQLSTATE, SQLERRM;
        RETURN 500;
END;
$function$;
    """)
