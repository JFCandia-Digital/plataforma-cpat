"""0158_elimina las funciones _res de public

Las migraciones optimiza_* dejaron en public una copia de 12 funciones originales
con el sufijo _res, y la adc7de565102 archivó ahí f_estadisticas_nomina y
f_pa_envia_notificaciones con el mismo sufijo. Ninguna de las 14 se usa: no las
llama el backend ni ninguna función, vista o trigger, y nada depende de ellas.

Se eliminan con IF EXISTS porque no todos los ambientes las tienen. Sin CASCADE:
si algún objeto depende de una de ellas, la migración falla en vez de borrarlo.

El downgrade las recrea con la definición que tienen en la base local con la
8b6f20dab3de aplicada (las 12 copias coinciden con el cuerpo de la migración que
las creó). Hace falta porque los downgrades de esas migraciones usan DROP FUNCTION
sin IF EXISTS o ALTER FUNCTION ... SET SCHEMA y fallarían si no existen. Las
funciones recreadas quedan a nombre del usuario que corre el downgrade y con los
permisos por defecto.

Revision ID: 91e264fabb44
Revises: 8b6f20dab3de
Create Date: 2026-11-19 23:39:52.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "91e264fabb44"
down_revision = "8b6f20dab3de"
branch_labels = None
depends_on = None

F_CHEQUEO_DIGITAL_RES = r"""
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
$function$
"""

F_DETECTA_CIERRE_RES = r"""
CREATE OR REPLACE FUNCTION public.f_detecta_cierre_res(id_institucion integer, id_perfil integer)
 RETURNS boolean
 LANGUAGE plpgsql
AS $function$
                declare
                    cursor1 refcursor;
                    _result Bool := false;
                    _periodo RECORD;
                    _periodo_actual RECORD;
                    _estados_periodos RECORD;
                    _inssql varchar := '';
                    -- Parametros
                    --   1 = id_institucion
                    --   2 = id_periodo
                    /* Estados a validar según perfil */
                    -- 2 Coordinador de transformacion digital 	=> (5 Enviado por el CTD)
                    -- 3 Autoridad Institucional 				=> (4 Aprobado por la autoridad)
                    /* Ejemplo de como invocar la función */
                    -- select * from cpat.f_detecta_cierre(133,3);
                begin
                    SET datestyle='ISO, DMY';
                    _inssql = 'select * from cpat.periodos_instituciones pi where oae_id = ' || id_institucion;

                    open cursor1 for execute _inssql;
                    fetch cursor1 into _estados_periodos;
                    while found loop

                        if(id_perfil = 3 and _estados_periodos.estado = 4) then
                        -- caso Autoridad
                            _result := true;
                        end if;

                        if(id_perfil = 2) then
                        -- caso CTD	
                            --se busca el ultimo periodo vigente o actual
                            if((select count(1) from cpat.periodos p where p.fecha_inicio < now() and p.fecha_fin > now()) = 0) then
                                select * from cpat.periodos p where p.fecha_fin < now() order by p.id desc limit 1 into _periodo;
                            else
                                select * from cpat.periodos p where p.fecha_inicio < now() and p.fecha_fin > now() into _periodo;
                            end if;

                            select * from cpat.periodos_instituciones pi where pi.oae_id = id_institucion and pi.periodo_id = _periodo.id into _periodo_actual;
                            if(_periodo_actual.estado = 5) then
                                _result := true;
                            end if;
                        end if;
                    fetch cursor1 into _estados_periodos;
                    end loop;
                    close cursor1;

                    return _result;
            exception
                when others then
                _inssql = 'Error grave f_detecta_cierre: ' || SQLERRM || ';';
                raise notice '%', _inssql::text;
                
                return false;
            end;
            $function$
"""

F_DOCUMENTOS_REQUERIDOS_RES = r"""
CREATE OR REPLACE FUNCTION public.f_documentos_requeridos_res(text[])
 RETURNS SETOF cpat.t_documentos_requeridos
 LANGUAGE plpgsql
AS $function$
declare
    varReturn cpat.t_documentos_requeridos;
    _procedimiento RECORD;
    _validado_autoridad boolean;
    _datos alias for $1;
    _inssql varchar := '';
    cursor1 refcursor;
    _estado_interop int4;

    -- Parametros
    --   1 = Nivel central/Municipios (0/1)
    --   2 = id_institucion
    --   2 = id_procedimiento
    /* Ejemplo de como invocar la función */
	--ejecucion general
    -- select * from cpat.f_documentos_requeridos(array['','','']);
    --ejecucion nivel central
    -- select * from cpat.f_documentos_requeridos(array['0','','']);
    -- ejecucion municipal
    -- select * from cpat.f_documentos_requeridos(array['1','','']);
    -- ejecucion por institucion
    -- select * from cpat.f_documentos_requeridos(array['','129','']);
    -- ejecucion por procedimiento
    -- select * from cpat.f_documentos_requeridos(array['','','600']);
    
    
    --DROP TYPE cpat.t_documentos_requeridos;
    /* 
    CREATE TYPE cpat.t_documentos_requeridos AS (
        codigo_procedimiento varchar(30),
        nombre_proceso_administrativo text,
        datos varchar(30),
        medios text,
        institucion_usuarios text,
        institucion_manual text,
        documento_usuarios text,
        nombre_usuarios text,
        tipo_manual text,
        documento_manual text,
        nombre_manual text,
        medio_interop text,
        dato_manual text,
        institucion_proveedora text,
        institucion_interopera text,
        servicio_web text,
        nombre_servicio_web text,
        nombre_set_de_datos text,
        estado_procedimiento text,
        id_procedimiento int4,
        codigo_rnt varchar(30),
        codigo_institucion varchar(30),
        nombre_institucion text,
        indice int4,
        region varchar(100),
        validado_autoridad varchar(10),
        tipo_registro text,
        grupo_ltd varchar(50),
        tipo_institucion varchar(50),
        estado_interop_id int4,
        estado_interop text
    );
    */
    
begin
    SET datestyle='ISO, DMY';

    _inssql = 'select 
        ic.id as institucion_id, ic.codigo, ic.descripcion as institucion, ic.grupo_ltd, ic.tipo, pa.codigo_procedimiento, pa.tipo_procedimiento, 
		pa.nombre_proceso_administrativo, pa.estado, r.id_procedimiento, pa.codigo_rnt, r.indice, ic.region,
		ic.afecta_ley_21180, ic.seguimiento_ltd, ic.clasificacion_bid,
        (select r1.id_alternativa from cpat.respuestas r1  where r1.id_pregunta  = 42 and r.id_procedimiento = r1.id_procedimiento  order by fecha_creacion desc limit 1) as datos_id,
        (select split_part(r1.texto_libre,''||'',1) from cpat.respuestas r1  where r1.id_pregunta  = 42 and r.id_procedimiento = r1.id_procedimiento  order by fecha_creacion desc limit 1) as datos_text,
        (select split_part(r2.texto_libre,''||'',1) from cpat.respuestas r2  where r2.id_pregunta  = 43 and r.id_procedimiento = r2.id_procedimiento  and r.indice = r2.indice  order by fecha_creacion desc limit 1) as medios_text,
        (select split_part(r3.texto_libre,''||'',1) from cpat.respuestas r3  where r3.id_pregunta  = 84 and r.id_procedimiento = r3.id_procedimiento  and r.indice = r3.indice  order by fecha_creacion desc limit 1) as institucion_usuarios_text,
        (select split_part(r4.texto_libre,''||'',1) from cpat.respuestas r4  where r4.id_pregunta  = 87 and r.id_procedimiento = r4.id_procedimiento  and r.indice = r4.indice  order by fecha_creacion desc limit 1) as institucion_manual_text,
        (select split_part(r5.texto_libre,''||'',1) from cpat.respuestas r5  where r5.id_pregunta  = 85 and r.id_procedimiento = r5.id_procedimiento  and r.indice = r5.indice  order by fecha_creacion desc limit 1) as documento_usuarios_text,
        (select split_part(r6.texto_libre,''||'',1) from cpat.respuestas r6  where r6.id_pregunta  = 86 and r.id_procedimiento = r6.id_procedimiento  and r.indice = r6.indice  order by fecha_creacion desc limit 1) as nombre_usuarios_text,
        (select split_part(r7.texto_libre,''||'',1) from cpat.respuestas r7  where r7.id_pregunta  = 88 and r.id_procedimiento = r7.id_procedimiento  and r.indice = r7.indice  order by fecha_creacion desc limit 1) as tipo_manual_text,
        (select split_part(r8.texto_libre,''||'',1) from cpat.respuestas r8  where r8.id_pregunta  = 89 and r.id_procedimiento = r8.id_procedimiento  and r.indice = r8.indice  order by fecha_creacion desc limit 1) as documento_manual_text,
        (select split_part(r9.texto_libre,''||'',1) from cpat.respuestas r9  where r9.id_pregunta  = 90 and r.id_procedimiento = r9.id_procedimiento  and r.indice = r9.indice  order by fecha_creacion desc limit 1) as nombre_manual_text,
        (select split_part(r10.texto_libre,''||'',1) from cpat.respuestas r10 where r10.id_pregunta = 91 and r.id_procedimiento = r10.id_procedimiento and r.indice = r10.indice order by fecha_creacion desc limit 1) as medio_interop_text,
        (select split_part(r11.texto_libre,''||'',1) from cpat.respuestas r11 where r11.id_pregunta = 92 and r.id_procedimiento = r11.id_procedimiento and r.indice = r11.indice order by fecha_creacion desc limit 1) as dato_manual_text,
        (select split_part(r12.texto_libre,''||'',1) from cpat.respuestas r12 where r12.id_pregunta = 93 and r.id_procedimiento = r12.id_procedimiento and r.indice = r12.indice order by fecha_creacion desc limit 1) as institucion_proveedora_text,
        (select split_part(r13.texto_libre,''||'',1) from cpat.respuestas r13 where r13.id_pregunta = 94 and r.id_procedimiento = r13.id_procedimiento and r.indice = r13.indice order by fecha_creacion desc limit 1) as institucion_interopera_text,
        (select split_part(r14.texto_libre,''||'',1) from cpat.respuestas r14 where r14.id_pregunta = 95 and r.id_procedimiento = r14.id_procedimiento and r.indice = r14.indice order by fecha_creacion desc limit 1) as servicio_web_text,
        (select split_part(r15.texto_libre,''||'',1) from cpat.respuestas r15 where r15.id_pregunta = 97 and r.id_procedimiento = r15.id_procedimiento and r.indice = r15.indice order by fecha_creacion desc limit 1) as nombre_servicio_web_text,
        (select split_part(r16.texto_libre,''||'',1) from cpat.respuestas r16 where r16.id_pregunta = 99 and r.id_procedimiento = r16.id_procedimiento and r.indice = r16.indice order by fecha_creacion desc limit 1) as nombre_set_de_datos_text
    from cpat.respuestas r 
    left join cpat.procedimiento_administrativo pa on r.id_procedimiento = pa.id
    left join cpat.instituciones ic on pa.id_institucion = ic.id 
    where pa.activo = true';
    
    if((length(_datos[3]) > 0) and (_datos[3]::integer > 0)) then
        _inssql = _inssql || ' and pa.id = ' || _datos[3]::integer;
	elsif(length(_datos[2]) > 0) then
        --raise notice 'Reporte de institucion';
        _inssql = _inssql || ' and ic.id = ' || _datos[2]::integer;
    elsif(length(_datos[1]) > 0) then
        --raise notice 'Reporte de admin';
        if(_datos[1]::integer = 0) then
            --raise notice 'Reporte de Nivel Central';
            _inssql = _inssql || ' and LOWER(ic.tipo) not in (''mun'',''municipalidad'')';
        else
            --raise notice 'Reporte de Municipios';
            _inssql = _inssql || ' and LOWER(ic.tipo) in (''mun'',''municipalidad'')';
        end if; 
    end if;

    _inssql = _inssql || ' and r.id_pregunta in (42,43,84,87,85,86,88,89,90,91,92,93,94,95,97,99) and 
        (select r1.id_alternativa from cpat.respuestas r1  where r1.id_pregunta  = 42 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) = 140
        group by ic.id, ic.codigo, ic.descripcion, ic.grupo_ltd, ic.tipo, pa.codigo_procedimiento, pa.tipo_procedimiento, pa.nombre_proceso_administrativo, pa.estado, 
		pa.codigo_rnt, r.id_procedimiento, r.indice, ic.region, ic.afecta_ley_21180, ic.seguimiento_ltd, ic.clasificacion_bid order by r.id_procedimiento';
          
	--raise notice '%', _inssql;
            
    open cursor1 for execute _inssql;
    fetch cursor1 into _procedimiento;
    while found loop
        
        varReturn := null;
        --raise notice 'id_alternativa: %',_procedimiento.datos_id;
        if(_procedimiento.datos_id = 140) then
                            
            varReturn.codigo_procedimiento := _procedimiento.codigo_procedimiento;
            varReturn.nombre_proceso_administrativo := _procedimiento.nombre_proceso_administrativo;       
            varReturn.datos := _procedimiento.datos_text;
            varReturn.datos := _procedimiento.datos_text;
            varReturn.medios := _procedimiento.medios_text;
            varReturn.institucion_usuarios := _procedimiento.institucion_usuarios_text;
            varReturn.institucion_manual := _procedimiento.institucion_manual_text;
            varReturn.documento_usuarios := _procedimiento.documento_usuarios_text;
            varReturn.nombre_usuarios := _procedimiento.nombre_usuarios_text;
            varReturn.tipo_manual := _procedimiento.tipo_manual_text;
            varReturn.documento_manual := _procedimiento.documento_manual_text;
            varReturn.nombre_manual := _procedimiento.nombre_manual_text;
            varReturn.medio_interop := _procedimiento.medio_interop_text;
            varReturn.dato_manual := _procedimiento.dato_manual_text;
            varReturn.institucion_proveedora := _procedimiento.institucion_proveedora_text;
            varReturn.institucion_interopera := _procedimiento.institucion_interopera_text;
            varReturn.servicio_web := _procedimiento.servicio_web_text;
            varReturn.nombre_servicio_web := _procedimiento.nombre_servicio_web_text;
            varReturn.nombre_set_de_datos := _procedimiento.nombre_set_de_datos_text;
            varReturn.estado_procedimiento := _procedimiento.estado;
            varReturn.id_procedimiento := _procedimiento.id_procedimiento;
            varReturn.codigo_rnt := _procedimiento.codigo_rnt;
            varReturn.codigo_institucion := _procedimiento.codigo;
            varReturn.nombre_institucion := _procedimiento.institucion;
            varReturn.indice := _procedimiento.indice;
            varReturn.region := _procedimiento.region;
            varReturn.grupo_ltd := _procedimiento.grupo_ltd;

            case 
                when _procedimiento.clasificacion_bid is true then varReturn.clasificacion_bid := 'Sí';
                else varReturn.clasificacion_bid := null;
            end case;

            case 
                when _procedimiento.afecta_ley_21180 = '0' then varReturn.afecta_ltd := 'No';
                when _procedimiento.afecta_ley_21180 = '1' then varReturn.afecta_ltd := 'Sí';
                else varReturn.afecta_ltd := null;
            end case;
        
            case 
                when _procedimiento.seguimiento_ltd = '0' then varReturn.seguimiento_ltd := 'No';
                when _procedimiento.seguimiento_ltd = '1' then varReturn.seguimiento_ltd := 'Sí';
                when _procedimiento.seguimiento_ltd = '2' then varReturn.seguimiento_ltd := 'Sí, Seguimiento Corfo';
                when _procedimiento.seguimiento_ltd = '3' then varReturn.seguimiento_ltd := 'Sí, Seguimiento Hospitales';
				when _procedimiento.seguimiento_ltd = '4' then varReturn.seguimiento_ltd := 'Sí, Voluntario';
                else varReturn.seguimiento_ltd := null;
            end case;

            select * from cpat.f_estado_interop(_procedimiento.id_procedimiento) into _estado_interop;

            varReturn.estado_interop_id := _estado_interop;
            case
                -- Estado interop
                WHEN _estado_interop = 4 THEN varReturn.estado_interop := 'Interopera electrónicamente a través de la RIE';
                WHEN _estado_interop = 3 THEN varReturn.estado_interop := 'Interopera electrónicamente';
                WHEN _estado_interop = 2 THEN varReturn.estado_interop := 'Interoperabilidad electrónica parcial';
                WHEN _estado_interop = 1 THEN varReturn.estado_interop := 'No interopera electrónicamente';
                else varReturn.estado_interop := null;
            end case;

            /* tipo de registro */
            case
                WHEN _procedimiento.tipo_procedimiento = 'PA' THEN varReturn.tipo_registro := 'Procedimiento administrativo de función común';
                WHEN _procedimiento.tipo_procedimiento = 'PT' THEN varReturn.tipo_registro := 'Procedimiento administrativo de función específica';
                WHEN _procedimiento.tipo_procedimiento = 'TR' THEN varReturn.tipo_registro := 'Otra Tramitación';
                else null;
            end case;

            /* validación de autoridad */
            select * from cpat.f_detecta_cierre(_procedimiento.institucion_id,3) into _validado_autoridad;
            case 
                when _validado_autoridad is true then varReturn.validado_autoridad := 'Sí';
                else varReturn.validado_autoridad := null;
            end case;    

            case 
                when LOWER(_procedimiento.tipo) in ('mun','municipalidad') then varReturn.tipo_institucion := 'Municipalidad';
                else varReturn.tipo_institucion := 'Nivel central';
            end case;
            
            return next varReturn;
                    
        end if;
            
    fetch cursor1 into _procedimiento;
    end loop;
    close cursor1;

exception
    when others then
    _inssql = 'Error grave f_marco_normativo: ' || SQLERRM || ';';
    raise notice '%', _inssql::text;
    
    return next varReturn;
end;
$function$
"""

F_ESTADISTICAS_NOMINA_RES = r"""
CREATE OR REPLACE FUNCTION public.f_estadisticas_nomina_res(text[])
 RETURNS SETOF cpat.t_nomina_pa
 LANGUAGE plpgsql
AS $function$
    declare
        varReturn cpat.t_nomina_pa;
        _procedimiento RECORD;
        _respuestas RECORD;
        _periodo_actual RECORD;
        _periodo_anterior RECORD;
        _estado_actual RECORD;
        _estado_anterior RECORD;
        _tipo_moneda_monto RECORD;
        _datos alias for $1;
        _inssql varchar := '';
        _ressql varchar := '';
        _perisql varchar := '';
        cursor1 refcursor;
        cursor2 refcursor;
        state text;
        _validado_ctd boolean;  
        _validado_autoridad boolean;
        _estado_interop int4;
        _estado_notificacion int4;
		_ministerio RECORD;

        -- Parametros
        --   1 = Nivel central/Municipios (0/1)
        --   2 = id_institucion
        --   3 = id_procedimiento
        /* Ejemplo de como invocar la función */
        /* ejecucion general */
        -- select * from cpat.f_estadisticas_nomina(array['','','']);
        /* ejecucion nivel central */
        -- select * from cpat.f_estadisticas_nomina(array['0','','']);
        /* ejecucion municipal */
        -- select * from cpat.f_estadisticas_nomina(array['1','','']);
        /* ejecucion por institucion */
        -- select * from cpat.f_estadisticas_nomina(array['','578','']);
        /* ejecucion por procedimiento */
        -- select * from cpat.f_estadisticas_nomina(array['','','3033']);
begin
    SET datestyle='ISO, DMY';

    --raise notice 'datos %',_datos[1];
    --raise notice 'datos %',_datos[2];
    
    _inssql = 'select 
            ic.codigo,
            ic.descripcion as nombre_institucion,
            ic.tipo,
            ic.sigla, 
            ic.grupo_ltd, 
            ic.region, 
            ic.tipologia_subdere, 
            ic.indicador_transformacion_digital,
			ic.ministerio_seguimiento,
            pa.id,
            pa.codigo_procedimiento,
            pa.nombre_proceso_administrativo,
            pa.tipo_procedimiento,
            pa.id_institucion,
            pa.activo,
            pa.estado,
            pa.descripcion,
            pa.codigo_rnt,
            pa.digital,
            pa.fecha_creacion,
            pa.fecha_actualizacion,
            pa.fecha_eliminacion
        from cpat.procedimiento_administrativo pa
        left join cpat.instituciones ic on pa.id_institucion = ic.id 
        where pa.activo = true';
                
    if((length(_datos[3])) > 0 and (_datos[3]::integer > 0)) then
        _inssql = _inssql || ' and pa.id = ' || _datos[3]::integer;
    elsif(length(_datos[2]) > 0) then
        --raise notice 'Reporte de institucion';
        _inssql = _inssql || ' and ic.id = ' || _datos[2]::integer;
    elsif(length(_datos[1]) > 0) then
        --raise notice 'Reporte de admin';
        if(_datos[1]::integer = 0) then
            --raise notice 'Reporte de Nivel Central';
            _inssql = _inssql || ' and LOWER(ic.tipo) not in (''mun'',''municipalidad'')';
        else
            --raise notice 'Reporte de Municipios';
            _inssql = _inssql || ' and LOWER(ic.tipo) in (''mun'',''municipalidad'')';
        end if; 
    end if;

    _inssql = _inssql || ' order by pa.id asc';

    --raise notice '_inssql %', _inssql;

    -- Se busca periodo activo o ultimo periodo de actualización cerrado   
    if((select count(1) from cpat.periodos p where p.fecha_inicio < now() and p.fecha_fin > now()) = 0) then
        select * from cpat.periodos p where p.fecha_fin < now() order by p.id desc limit 1 into _periodo_actual;
    else
        select * from cpat.periodos p where p.fecha_inicio < now() and p.fecha_fin > now() into _periodo_actual;
    end if;

    select * from cpat.periodos p where p.id < _periodo_actual.id order by id desc limit 1 into _periodo_anterior;
    
    open cursor1 for execute _inssql;
    fetch cursor1 into _procedimiento;
    while found loop

        varReturn := null;
    
		IF _procedimiento.ministerio_seguimiento ~ '^[0-9]+$' THEN 
			select m.codigo, m.descripcion from cpat.instituciones m where m.id = _procedimiento.ministerio_seguimiento::int into _ministerio;

        	varReturn.codigo_ministerio := _ministerio.codigo;
        	varReturn.ministerio := _ministerio.descripcion;
		END IF;
                
        case
                -- Tipo de procedimiento
            WHEN _procedimiento.tipo_procedimiento = 'PA' THEN varReturn.tipo_registro := 'Procedimiento administrativo de función común';
            WHEN _procedimiento.tipo_procedimiento = 'PT' THEN varReturn.tipo_registro := 'Procedimiento administrativo de función específica';
            WHEN _procedimiento.tipo_procedimiento = 'TR' THEN varReturn.tipo_registro := 'Otra Tramitación';
            else null;
        end case;
        
        case
                -- Soporte electronico
            WHEN _procedimiento.digital is true THEN varReturn.soporte_electronico := 'sí';
            else null;
        end case;

        case 
            when _procedimiento.indicador_transformacion_digital is true then varReturn.indicador_transformacion_digital := 'Sí';
            else varReturn.indicador_transformacion_digital := null;
        end case;

        case 
            when LOWER(_procedimiento.tipo) in ('mun','municipalidad') then varReturn.tipo_institucion := 'Municipalidad';
            else varReturn.tipo_institucion := 'Nivel central';
        end case;

        select * from cpat.f_detecta_cierre(_procedimiento.id_institucion,2) into _validado_ctd;    
        case 
            when _validado_ctd is true then varReturn.validado_ctd := 'Sí';
            else varReturn.validado_ctd := null;
        end case;

        select * from cpat.f_detecta_cierre(_procedimiento.id_institucion,3) into _validado_autoridad;
        case 
            when _validado_autoridad is true then varReturn.validado_autoridad := 'Sí';
            else varReturn.validado_autoridad := null;
        end case;
    

        varReturn.codigo_institucion := _procedimiento.codigo;
        varReturn.nombre_institucion := _procedimiento.nombre_institucion;
        varReturn.detalle_tipo_institucion := _procedimiento.tipo;
        varReturn.grupo_ltd := _procedimiento.grupo_ltd;
        varReturn.region := _procedimiento.region;
        varReturn.sigla := _procedimiento.sigla;
        varReturn.tipologia_subdere := _procedimiento.tipologia_subdere;
        varReturn.id_registro := _procedimiento.id;
        varReturn.codigo_registro := _procedimiento.codigo_procedimiento;
        varReturn.nombre_registro := _procedimiento.nombre_proceso_administrativo;
        varReturn.id_institucion := _procedimiento.id_institucion;
        varReturn.activo := _procedimiento.activo;
        varReturn.estado_registro := _procedimiento.estado;
        varReturn.descripcion_registro := _procedimiento.descripcion;
        varReturn.codigo_rnt := _procedimiento.codigo_rnt;

        select * from cpat.f_estado_interop(_procedimiento.id) into _estado_interop;

        varReturn.estado_interop_id := _estado_interop;
        case
            -- Estado interop
            WHEN _estado_interop = 4 THEN varReturn.estado_interop := 'Interopera electrónicamente a través de la RIE';
            WHEN _estado_interop = 3 THEN varReturn.estado_interop := 'Interopera electrónicamente';
            WHEN _estado_interop = 2 THEN varReturn.estado_interop := 'Interoperabilidad electrónica parcial';
            WHEN _estado_interop = 1 THEN varReturn.estado_interop := 'No interopera electrónicamente';
            else varReturn.estado_interop := null;
        end case;

        select * from cpat.f_estado_notificaciones(_procedimiento.id) into _estado_notificacion;

        varReturn.estado_notificacion_id := _estado_notificacion;
        case
            -- Estado notificación
            WHEN _estado_notificacion = 2 THEN varReturn.estado_notificacion := 'Medios electrónicos';
            WHEN _estado_notificacion = 1 THEN varReturn.estado_notificacion := 'Medios físicos';
            else varReturn.estado_notificacion := null;
        end case;
                
        _ressql = 'select 
            r.id_pregunta, 
            r.id_alternativa, 
            r.id_procedimiento,
            r.texto_libre,
            a.labels 
        FROM cpat.respuestas r
        join cpat.preguntas p on r.id_pregunta = p.id_pregunta 
        join cpat.alternativas a on r.id_alternativa = a.id_alternativa
        where r.id_procedimiento = '|| _procedimiento.id ||
        ' order by p.secuencia asc';
    
        open cursor2 for execute _ressql;
        fetch cursor2 into _respuestas;
        while found loop
            
            -- raise notice 'respuestas: %',_respuestas;
    
            case
                -- 4 Área responsable
                WHEN _respuestas.id_pregunta = 4 THEN varReturn.area_responsable := _respuestas.labels;
                
                -- 5 Cargo del o la responsable
                WHEN _respuestas.id_pregunta = 5 THEN varReturn.cargo_responsable := _respuestas.labels;
                
                -- 6 Tipo de inicio
                WHEN _respuestas.id_pregunta = 6 THEN varReturn.tipo_inicio := _respuestas.labels;
                
                -- 68 Acto de inicio
                WHEN _respuestas.id_pregunta = 68 THEN varReturn.acto_inicio := _respuestas.labels;
                
                -- 69 Acto de término
                WHEN _respuestas.id_pregunta = 69 THEN varReturn.acto_termino := _respuestas.labels;
                
                -- 8 Producto institucional relacionado
                WHEN _respuestas.id_pregunta = 8 THEN varReturn.producto := _respuestas.labels;
                
                -- 9 Número Ley
                WHEN _respuestas.id_pregunta = 9 THEN varReturn.numero_ley := _respuestas.texto_libre;
                
                -- 10   URL de la Ley en LeyChile (Biblioteca del Congreso Nacional de Chile)
                WHEN _respuestas.id_pregunta = 10 THEN varReturn.url_ley := _respuestas.texto_libre;
            
                -- 11 Otras fuentes normativas
                WHEN _respuestas.id_pregunta = 11 THEN varReturn.otras_fuentes := _respuestas.labels;
            
                -- 12   Tipo de fuente(s) normativa(s)
                WHEN _respuestas.id_pregunta = 12 THEN varReturn.tipo_fuentenormativa := split_part(_respuestas.texto_libre,'||',1);
            
                -- 15   Pago asociado
                WHEN _respuestas.id_pregunta = 15 THEN varReturn.pago_asociado := _respuestas.labels;
            
                /* 
                -- 16   Tipo de moneda para realizar pago
                WHEN _respuestas.id_pregunta = 16 THEN varReturn.tipo_moneda := _respuestas.labels;
                
                -- 17   Monto a pagar
                WHEN _respuestas.id_pregunta = 17 THEN varReturn.monto := split_part(_respuestas.texto_libre,'||',1);
                */
                -- 18   Tipo de usuario(a)
                WHEN _respuestas.id_pregunta = 18 THEN varReturn.tipo_usuario := _respuestas.labels;
                
                -- 19   Segmento de usuarios(as)
                WHEN _respuestas.id_pregunta = 19 THEN varReturn.segmento_usuarios := _respuestas.labels;
                /*
                -- 20   Relación con el Registro Social de Hogares (RSH) y/o con el Registro de Información Social (RIS) para la selección de sus usuarios
                WHEN _respuestas.id_pregunta = 20 THEN varReturn.relacion_rsh := _respuestas.texto_libre;
                */
                -- 105  Disponibilidad para su realización
                WHEN _respuestas.id_pregunta = 105 THEN varReturn.disponibilidad := _respuestas.labels;
                
                -- 23   Nivel de digitalización
                WHEN _respuestas.id_pregunta = 23 THEN varReturn.nivel_digitalizacion := _respuestas.labels;
                -- 24   Fecha de digitalización
                WHEN _respuestas.id_pregunta = 24 THEN varReturn.fecha_digitalizacion := _respuestas.texto_libre;
            
                /*
                -- 26   Canal(es) disponible(s) de atención
                WHEN _respuestas.id_pregunta = 26 then                    
                    case
                        -- 94   Canal digital
                        WHEN _respuestas.id_alternativa = 94 THEN varReturn.canal_digital := 'Sí';
                        -- 95   Canal presencial
                        WHEN _respuestas.id_alternativa = 95 THEN varReturn.canal_presencial := 'Sí';
                        -- 96   Canal telefónico
                        WHEN _respuestas.id_alternativa = 96 THEN varReturn.canal_telefonico := 'Sí';
                        -- 97   Módulos de autoatención
                        WHEN _respuestas.id_alternativa = 97 THEN varReturn.canal_autoatencion := 'Sí';
                        else null;
                    end case;
                */
                -- 27   Canal(es) transaccional(es)
                WHEN _respuestas.id_pregunta = 27 then
                    case
                        -- 98   Canal digital
                        WHEN _respuestas.id_alternativa = 98 THEN varReturn.canal_transaccional_digital := 'Sí';
                        -- 99   Canal presencial
                        WHEN _respuestas.id_alternativa = 99 THEN varReturn.canal_transaccional_presencial := 'Sí';
                        -- 100  Canal telefónico
                        WHEN _respuestas.id_alternativa = 100 THEN varReturn.canal_transaccional_telefonico := 'Sí';
                        -- 101  Módulos de autoatención
                        WHEN _respuestas.id_alternativa = 101 THEN varReturn.canal_transaccional_autoatencion := 'Sí';
                        else null;
                    end case;
                
                -- 28   Tipo de expediente
                WHEN _respuestas.id_pregunta = 28 THEN varReturn.tipo_expediente := _respuestas.labels;
                
                -- 29   Acceso al expediente electrónico por parte de los(as) interesados(as)
                WHEN _respuestas.id_pregunta = 29 THEN varReturn.acceso_expediente := _respuestas.labels;
                
                -- 62   URL del inicio
                WHEN _respuestas.id_pregunta = 62 THEN varReturn.url_inicio := _respuestas.texto_libre;
                
                -- 63   Ficha ChileAtiende relacionada
                WHEN _respuestas.id_pregunta = 63 THEN varReturn.ficha_chileAtiende := _respuestas.labels;
                
                -- 72   URL de ficha ChileAtiende
                WHEN _respuestas.id_pregunta = 72 THEN varReturn.url_ficha_chileAtiende := _respuestas.texto_libre;
                
                -- 30   Número de plataformas electrónicas que intervienen en el soporte electrónico
                WHEN _respuestas.id_pregunta = 30 THEN varReturn.numero_plataformas_electronicas := _respuestas.texto_libre;
                
                -- 32   Alcance de las plataformas electrónicas que soportan el registro
                WHEN _respuestas.id_pregunta = 32 THEN varReturn.alcance_plataformas_electronicas := _respuestas.labels;
                
                -- 100  Plataforma o sistema utilizado para la digitalización
                WHEN _respuestas.id_pregunta = 100 THEN
                    case
                        -- 241  SIMPLE con modalidad Saas (como servicio dispuesto por DGD)
                        WHEN _respuestas.id_alternativa = 241 THEN varReturn.plataforma_simple_saas := 'Sí';
                        -- 242  SIMPLE con modalidad On premise (instalación local o servidores propios)
                        WHEN _respuestas.id_alternativa = 242 THEN varReturn.plataforma_simple_onpremise := 'Sí';
                        -- 243  Plataformas desarrolladas por la misma institución (equipo propio de la institución)
                        WHEN _respuestas.id_alternativa = 243 THEN varReturn.plataforma_oae_interno := 'Sí';
                        -- 244  Plataformas desarrolladas por la misma institución (provisto externamente)
                        WHEN _respuestas.id_alternativa = 244 THEN varReturn.plataforma_oae_externo := 'Sí';
                        -- 245  Plataformas transversales provistas por el Estado
                        WHEN _respuestas.id_alternativa = 245 THEN varReturn.plataforma_transversales := 'Sí';
                        else null;
                    end case;
                
                -- 33   Mecanismo de autenticación digital               
                WHEN _respuestas.id_pregunta = 33 then
                    case
                        -- 117  No utiliza mecanismo de autenticación
                        WHEN _respuestas.id_alternativa = 117 THEN varReturn.autenticacion_no_utiliza := 'Sí';
                        -- 118  Utiliza ClaveÚnica
                        WHEN _respuestas.id_alternativa = 118 THEN varReturn.autenticacion_claveunica := 'Sí';
                        -- 119  Utiliza Clave Tributaria
                        WHEN _respuestas.id_alternativa = 119 THEN varReturn.autenticacion_clave_tributaria := 'Sí';
                        -- 120  Utiliza un mecanismo de autenticación propio
                        WHEN _respuestas.id_alternativa = 120 THEN varReturn.autenticacion_mecanismo_propio := 'Sí';
                        else null;
                    end case;
                
                -- 106 Mecanismo de autenticación digital para funcionarios
                WHEN _respuestas.id_pregunta = 106 THEN varReturn.autenticacion_funcionarios := _respuestas.labels;
                
                -- 34 Firma electrónica Avanzada
                WHEN _respuestas.id_pregunta = 34 THEN varReturn.firma_electronica := _respuestas.labels;
                
                -- 35 Notificación(es) practicada(s)
                WHEN _respuestas.id_pregunta = 35 THEN varReturn.notificaciones := _respuestas.labels;
                
                -- 36   Etapa en la que se practica(n) la(s) notificación(es)
                WHEN _respuestas.id_pregunta = 36 then
                    case
                        -- 128  Etapa de inicio
                        WHEN _respuestas.id_alternativa = 128 THEN varReturn.etapa_inicio := 'Sí';
                        -- 129  Etapa de instrucción
                        WHEN _respuestas.id_alternativa = 129 THEN varReturn.etapa_instruccion := 'Sí';
                        -- 130  Etapa de finalización
                        WHEN _respuestas.id_alternativa = 130 THEN varReturn.etapa_finalizacion := 'Sí';
                        else varReturn.etapa_finalizacion := '';
                    end case;
                
                -- 37   Medio utilizado para notificar en la etapa de iniciación
                WHEN _respuestas.id_pregunta = 37 THEN varReturn.medio_iniciacion := _respuestas.labels;
                
                -- 73   Medio utilizado para notificar en la etapa de instrucción
                WHEN _respuestas.id_pregunta = 73 THEN varReturn.medio_instruccion := _respuestas.labels;
                
                -- 74   Medio utilizado para notificar en la etapa de finalización
                WHEN _respuestas.id_pregunta = 74 THEN varReturn.medio_finalizacion := _respuestas.labels;
            
                -- 66   Medio utilizado para enviar comunicaciones
                WHEN _respuestas.id_pregunta = 66 THEN varReturn.medio_comunicaciones := _respuestas.labels;
            
                -- 67   Medio utilizado para enviar comunicaciones personales o de seguimiento
                WHEN _respuestas.id_pregunta = 67 THEN varReturn.medio_comunicaciones_personales := _respuestas.labels;
            
                -- 42   Dato, documentos(certificados) y/o expedientes en poder de otros órganos de la Administración del Estado
                WHEN _respuestas.id_pregunta = 42 THEN varReturn.datos_documentos_en_oae := _respuestas.labels;
            
                -- 43   Medio utilizado para obtener el dato, documento (certificado) y/o expediente
                WHEN _respuestas.id_pregunta = 43 THEN varReturn.datos_documentos_en_oae_medio := _respuestas.labels;
            
                -- 59   Documento(s) notarial(es) 
                WHEN _respuestas.id_pregunta = 59 THEN varReturn.documento_notarial := _respuestas.labels;
            
                -- 60   Nombre del documento notarial relacionado
                WHEN _respuestas.id_pregunta = 60 THEN varReturn.documento_notarial_nombre := _respuestas.texto_libre;
            
                -- 101  Medio utilizado para enviar comunicaciones oficiales entre órganos de la Administración del Estado
                WHEN _respuestas.id_pregunta = 101 THEN varReturn.medio_comunicaciones_oficiales_oae := _respuestas.labels;
            
                -- 61   Opcionalmente se puede dejar cualquier información considerada relevante sobre este registro
                --WHEN _respuestas.id_pregunta = 61 THEN varReturn.observaciones := _respuestas.texto_libre;

                -- 109	Programa social relacionado
                WHEN _respuestas.id_pregunta = 109 THEN varReturn.programa_social_relacionado := _respuestas.labels;
            
                -- 107	Inicio de solicitud
                WHEN _respuestas.id_pregunta = 107 THEN varReturn.inicio_solicitud := _respuestas.labels;

                ELSE null;                    
            end case;


            /*
            -- 15   Pago asociado
            IF _respuestas.id_pregunta = 15 THEN
                --166	En algunos casos
                --62	No
                --61	Sí
                --_tipo_moneda_monto := null;
                IF _respuestas.id_alternativa in (61,166) THEN

                    select array_to_string(
                        array_agg(
                            CONCAT(split_part(r.texto_libre,'||',1) , ' - ',  
                                (
                                    select split_part(r2.texto_libre,'||',1) 
                                    from cpat.respuestas r2 
                                    where r2.id_pregunta = 17 and r2.id_procedimiento = r.id_procedimiento and r.indice = r2.indice limit 1
                                )
                            ) 
                        )
                    , '   |   ') as tipo_moneda_monto
                    from cpat.respuestas r where r.id_pregunta in (16) and r.id_procedimiento = _respuestas.id_procedimiento
                    into _tipo_moneda_monto;

                    varReturn.tipo_moneda_monto := _tipo_moneda_monto.tipo_moneda_monto;

                END IF;
            END IF;
            */

            --varReturn.fecha_creacion := _procedimiento.fecha_creacion;
            --varReturn.fecha_actualizacion := _procedimiento.fecha_actualizacion;
            --varReturn.fecha_eliminacion := _procedimiento.fecha_eliminacion;
            
        fetch cursor2 into _respuestas;
        end loop;
        close cursor2;
            
        return next varReturn;
    fetch cursor1 into _procedimiento;
    end loop;
    close cursor1;
exception
    when others then
        _inssql = 'Error grave f_estadisticas_nomina: ' || SQLERRM || ';';
        raise notice '%', _inssql::text;
                            
        return next varReturn;
end;
$function$
"""

F_ESTADO_AVANCE_RES = r"""
CREATE OR REPLACE FUNCTION public.f_estado_avance_res(text[])
 RETURNS SETOF cpat.t_estado_avance
 LANGUAGE plpgsql
AS $function$
declare
    varReturn cpat.t_estado_avance;
    _institucion RECORD;
    _estadisticas RECORD;
	_fecha_validacion RECORD;
    _estados_periodos JSON;
    _tiene_ctd integer;
    _validado_ctd boolean;	
    _validado_autoridad boolean;
    _datos alias for $1;
    _inssql varchar := '';
    _persql varchar := '';
    cursor1 refcursor;
    cursor2 refcursor;
	_ministerio RECORD;

    -- Parametros
    --   1 = Año a consultar
    /* Ejemplo de como invocar la función */
    -- select * from cpat.f_estado_avance(array['2025']);
    
    -- DROP TYPE cpat.t_estado_avance;
    /*
    CREATE TYPE cpat.t_estado_avance AS (
        codigo_ministerio varchar(50),
        ministerio text,
        id_institucion int4,
        codigo_institucion varchar(50),
        nombre_institucion text,
        tiene_ctd varchar(50),
        afecta_ltd varchar(10),
        seguimiento_ltd text,
        sigla varchar(50),
        indicador_transformacion_digital varchar(50),
        tipo_institucion varchar(50),
        detalle_tipo_institucion varchar(50),
        grupo_ltd varchar(50),
        region varchar(200),
        tipologia_subdere varchar(50),
        validado_autoridad varchar(10),
        fecha_validacion_autoridad text,
        validado_ctd varchar(10),
        codigo_seguimiento varchar(50),
        procedimientos_administrativos int4,
        otras_tramitaciones int4,
        total_procedimientos_administrativos_tramitaciones int4,
        procedimientos_administrativos_digitales int4,
        otras_tramitaciones_digitales int4,
        total_procedimientos_administrativos_tramitaciones_digitales int4,
        porcentaje_pa varchar(30),
        porcentaje_tr varchar(30),
        porcentaje_pa_tr varchar(30),
        estados_periodos json,
        clasificacion_bid varchar(10)
    );
    */
    
    begin
        SET datestyle='ISO, DMY';

        --raise notice 'datos %',_datos[1];
        _inssql = 'select i.id, i.codigo, i.descripcion, i.sigla, i.codigo_seguimiento, i.afecta_ley_21180, 
                i.seguimiento_ltd, i.tipo, i.grupo_ltd, i.region, i.indicador_transformacion_digital, 
				i.tipologia_subdere, i.clasificacion_bid, i.ministerio_seguimiento
                from cpat.instituciones i where i.vigente = true order by i.descripcion asc';
            
        --raise notice 'sql: %',_inssql;
                
        open cursor1 for execute _inssql;
        fetch cursor1 into _institucion;
        while found loop
            --raise notice 'institucion id: %',_institucion.id;
            _estados_periodos := null;
            _tiene_ctd := 0;
            varReturn := null;               
            varReturn.id_institucion := _institucion.id;
            varReturn.codigo_institucion := _institucion.codigo;
            varReturn.nombre_institucion := _institucion.descripcion;
            varReturn.sigla := _institucion.sigla;
            varReturn.codigo_seguimiento := _institucion.codigo_seguimiento;
            varReturn.detalle_tipo_institucion := _institucion.tipo;
            varReturn.grupo_ltd := _institucion.grupo_ltd;
            varReturn.region := _institucion.region;
            varReturn.tipologia_subdere := _institucion.tipologia_subdere;

		IF _institucion.ministerio_seguimiento ~ '^[0-9]+$' THEN 
			select m.codigo, m.descripcion from cpat.instituciones m where m.id = _institucion.ministerio_seguimiento::int into _ministerio;

        	varReturn.codigo_ministerio := _ministerio.codigo;
        	varReturn.ministerio := _ministerio.descripcion;
		END IF;

            case 
                when _institucion.clasificacion_bid is true then varReturn.clasificacion_bid := 'Sí';
                else varReturn.clasificacion_bid := null;
            end case;

            select count(1) from cpat.usuarios_instituciones_perfiles uip where uip.perfil_id = 2 and uip.oae_id = _institucion.id into _tiene_ctd;
            if (_tiene_ctd = 0) then
                varReturn.tiene_ctd := '';
            else
                varReturn.tiene_ctd := 'Sí';
            end if;

            case 
                when _institucion.indicador_transformacion_digital is true then varReturn.indicador_transformacion_digital := 'Sí';
                else varReturn.indicador_transformacion_digital := null;
            end case;

            case 
                when _institucion.afecta_ley_21180 = '0' then varReturn.afecta_ltd := 'No';
                when _institucion.afecta_ley_21180 = '1' then varReturn.afecta_ltd := 'Sí';
                else varReturn.afecta_ltd := null;
            end case;
        
            case 
                when _institucion.seguimiento_ltd = '0' then varReturn.seguimiento_ltd := 'No';
                when _institucion.seguimiento_ltd = '1' then varReturn.seguimiento_ltd := 'Sí';
                when _institucion.seguimiento_ltd = '2' then varReturn.seguimiento_ltd := 'Sí, Seguimiento Corfo';
                when _institucion.seguimiento_ltd = '3' then varReturn.seguimiento_ltd := 'Sí, Seguimiento Hospitales';
				when _institucion.seguimiento_ltd = '4' then varReturn.seguimiento_ltd := 'Sí, Voluntario';
                else varReturn.seguimiento_ltd := null;
            end case;
        
            case 
                when LOWER(_institucion.tipo) in ('mun','municipalidad') then varReturn.tipo_institucion := 'Municipalidad';
                else varReturn.tipo_institucion := 'Nivel central';
            end case;

            select * from cpat.f_detecta_cierre(_institucion.id,2) into _validado_ctd;	
            --raise notice '_validado_ctd: %',_validado_ctd;
            case 
                when _validado_ctd is true then varReturn.validado_ctd := 'Sí';
                else varReturn.validado_ctd := null;
            end case;

            select * from cpat.f_detecta_cierre(_institucion.id,3) into _validado_autoridad;
            --raise notice '_validado_autoridad: %',_validado_autoridad;
            case 
                when _validado_autoridad is true then varReturn.validado_autoridad := 'Sí';
                else varReturn.validado_autoridad := null;
            end case;

			select * from cpat.periodos_instituciones pi2 where pi2.estado = 4 and pi2.oae_id = _institucion.id order by pi2.fecha_cierre asc limit 1 
			into _fecha_validacion;

			
			case 
                when _fecha_validacion.fecha_cierre is not null then 
					varReturn.fecha_validacion_autoridad := TO_CHAR(_fecha_validacion.fecha_cierre::timestamp, 'dd-mm-yyyy HH24:MI');
                else varReturn.fecha_validacion_autoridad := null;
            end case;
			
            
            select
                SUM (CASE WHEN pa.tipo_procedimiento in ('PA','PT') THEN 1 ELSE 0 END ) as procedimientos,
                SUM (CASE WHEN pa.tipo_procedimiento in ('TR')THEN 1 ELSE 0 END) as tramitaciones,
                SUM (CASE WHEN pa.tipo_procedimiento in ('PA','PT','TR') THEN 1 ELSE 0 END) as total_procedimientos_tramitaciones,
                SUM (CASE WHEN (pa.tipo_procedimiento in ('PA','PT')) and (pa.digital = true) THEN 1 ELSE 0 END) as procedimientos_digitales,
                SUM (CASE WHEN (pa.tipo_procedimiento in ('TR')) and (pa.digital = true) THEN 1 ELSE 0 END) as tramitaciones_digitales,
                SUM (CASE WHEN (pa.tipo_procedimiento in ('PA','PT','TR')) and (pa.digital = true) THEN 1 ELSE 0 END) as total_procedimientos_tramitaciones_digitales
            from cpat.procedimiento_administrativo pa 
            where pa.activo = true AND pa.estado in ('Completado','Pendiente') 
            and pa.id_institucion = _institucion.id into _estadisticas;
            
            --raise notice 'cifras: %',_estadisticas;
            varReturn.procedimientos_administrativos := _estadisticas.procedimientos;
            varReturn.otras_tramitaciones := _estadisticas.tramitaciones;
            varReturn.total_procedimientos_administrativos_tramitaciones := _estadisticas.total_procedimientos_tramitaciones;
            varReturn.procedimientos_administrativos_digitales := _estadisticas.procedimientos_digitales;
            varReturn.otras_tramitaciones_digitales := _estadisticas.tramitaciones_digitales;
            varReturn.total_procedimientos_administrativos_tramitaciones_digitales := _estadisticas.total_procedimientos_tramitaciones_digitales;
        
            if (_estadisticas.procedimientos_digitales > 0) then
                varReturn.porcentaje_pa := ROUND(((_estadisticas.procedimientos_digitales * 100) / _estadisticas.procedimientos), 2);
            else
                varReturn.porcentaje_pa := 0;
            end if;
        
            if (_estadisticas.tramitaciones_digitales > 0) then
                varReturn.porcentaje_tr := ROUND(((_estadisticas.tramitaciones_digitales * 100)/_estadisticas.tramitaciones), 2);
            else
                varReturn.porcentaje_tr := 0;
            end if;
        
            if (_estadisticas.total_procedimientos_tramitaciones_digitales > 0) then
                varReturn.porcentaje_pa_tr := ROUND(((_estadisticas.total_procedimientos_tramitaciones_digitales * 100)/_estadisticas.total_procedimientos_tramitaciones), 2);
            else
                varReturn.porcentaje_pa_tr := 0;
            end if;
        
            select json_agg(tb1) from (select 
	                p.id,
	                p.nombre as periodo,
	                TO_CHAR(pi.fecha_cierre::timestamp, 'dd-mm-yyyy HH24:MI') as fecha_cierre, 
	                ep.estado
	            from cpat.periodos_instituciones pi
	            right outer join  cpat.periodos p on pi.periodo_id = p.id and pi.oae_id = _institucion.id
	            left join cpat.estado_periodos ep on pi.estado = ep.id
				where EXTRACT(YEAR FROM p.fecha_inicio) = _datos[1]::INTEGER
			) tb1 into _estados_periodos;

            varReturn.estados_periodos := _estados_periodos;

            return next varReturn;
                    
        fetch cursor1 into _institucion;
        end loop;
        close cursor1;

exception
    when others then
    _inssql = 'Error grave f_estado_avance: ' || SQLERRM || ';';
    raise notice '%', _inssql::text;
        
        return next varReturn;
    end;
$function$
"""

F_ESTADO_INSTITUCION_RES = r"""
CREATE OR REPLACE FUNCTION public.f_estado_institucion_res(id_institucion integer, id_perfil integer)
 RETURNS boolean
 LANGUAGE plpgsql
AS $function$
        declare
            _institucion RECORD;
            _periodo RECORD;
            _estado_periodo RECORD;
            _inssql varchar := '';

            -- Parametros
            --   1 = id_institucion
            --   2 = id_periodo
            /* Ejemplo de como invocar la función */
            -- select * from cpat.f_estado_institucion(133,1);
            
        begin
            SET datestyle='ISO, DMY';

            if (id_perfil = 1) then
                return true;
            end if;
            
            select i.id, i.descripcion, i.indicador_transformacion_digital, i.tipo from cpat.instituciones i where id = id_institucion limit 1 into _institucion;

            -- se valida que no sea municipalidad
            if(LOWER(_institucion.tipo) not in ('mun','municipalidad')) then
                --raise notice 'No es municipio';
                -- se verifica que sea una institucion del indicador
                if(_institucion.indicador_transformacion_digital is true) then
                    --raise notice 'Es del indicador';
                    return true;
                    /*
                    -- Se busca periodo activo o ultimo periodo de actualización cerrado   
                    if((select count(1) from cpat.periodos p where p.fecha_inicio < now() and p.fecha_fin > now()) = 0) then
                        select * from cpat.periodos p where p.fecha_fin < now() order by p.id desc limit 1 into _periodo;
                    else
                        select * from cpat.periodos p where p.fecha_inicio < now() and p.fecha_fin > now() into _periodo;
                    end if;
                    --select * from cpat.periodos p where id = 9 into _periodo; 
            
                    select estado from cpat.periodos_instituciones where periodo_id = _periodo.id and oae_id = _institucion.id into _estado_periodo;
                    -- se verifica el estado de la institucion para el periodo actual
                    if (_estado_periodo.estado in (4,5,7))then
                        return true;
                    end if;
                    */
                end if;
            end if;

            return false;
        exception
            when others then
            _inssql = 'Error grave f_estado_institucion: ' || SQLERRM || ';';
            raise notice '%', _inssql::text;
            
            return false;
        end;
        $function$
"""

F_ESTADO_INTEROP_RES = r"""
CREATE OR REPLACE FUNCTION public.f_estado_interop_res(id_procedimiento integer)
 RETURNS integer
 LANGUAGE plpgsql
AS $function$
        declare
            _procedimiento RECORD;
            _documento RECORD;
        
            _inssql varchar := '';
            _itsql varchar := '';
            _result integer := 0;
            _total_documentos integer := 0;
            _interop integer := 0;
            _no_interop integer := 0;
            _total_rie integer := 0;
            _total_elec integer := 0;
            cursor1 refcursor;
        
            -- select * from cpat.procedimiento_administrativo where codigo_procedimiento = 'PT-SUB00063-00018'

            /* Ejemplo de como invocar la función */
            -- select * from cpat.f_estado_interop(11)
        begin
            SET datestyle='ISO, DMY';
        
            select pa.*,
                (select r.id_alternativa from cpat.respuestas r where r.id_procedimiento = pa.id and r.id_pregunta = 42 limit 1) as id_alternativa
            from cpat.procedimiento_administrativo pa where id = id_procedimiento into _procedimiento;

            if _procedimiento.id > 0 then

                _itsql = 'select 
                            r.id_procedimiento as id_registro, r.indice,
                            (select r1.id_alternativa from cpat.respuestas r1  where r1.id_pregunta  = 42 and r.id_procedimiento = r1.id_procedimiento  order by fecha_creacion desc limit 1) as datos_id,
                            (select r2.id_alternativa from cpat.respuestas r2 where r2.id_pregunta  = 43 and r.id_procedimiento = r2.id_procedimiento  and r.indice = r2.indice  order by fecha_creacion desc limit 1) as medios_id,
                            (select r10.id_alternativa from cpat.respuestas r10 where r10.id_pregunta = 91 and r.id_procedimiento = r10.id_procedimiento and r.indice = r10.indice order by fecha_creacion desc limit 1) as medio_interop_id    
                        from cpat.respuestas r 
                        left join cpat.procedimiento_administrativo pa on r.id_procedimiento = pa.id
                        left join cpat.instituciones ic on pa.id_institucion = ic.id 
                        where 
                            (select r1.id_alternativa from cpat.respuestas r1  where r1.id_pregunta  = 42 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) = 140
                            and pa.activo = true  
                            and r.id_procedimiento = ' || _procedimiento.id ||'
                            and r.id_pregunta in (43)
                        group by r.id_procedimiento, r.indice order by r.id_procedimiento, r.indice;';

                --RAISE NOTICE 'sql: %', _itsql;

                _total_documentos := 0;

                open cursor1 for execute _itsql;
                fetch cursor1 into _documento;
                while found loop
                    _total_documentos = (_total_documentos + 1);
                    -- 140  Sí
                    if _documento.datos_id = 140 then

                        if (_documento.medios_id = 145) then
                            _interop := (_interop + 1);
                            if (_documento.medio_interop_id = 213) then
                                -- Interopera electrónicamente a través de la RIE
                                _total_rie := (_total_rie + 1);
                            end if;
                            if (_documento.medio_interop_id = 214) then
                                -- Interopera electrónicamente
                                _total_elec := (_total_elec + 1);
                            end if;
                        end if;

                    else
                        _no_interop := (_no_interop + 1);
                    end if; 

                fetch cursor1 into _documento;
                end loop;
                close cursor1;

            
                --RAISE NOTICE '_total_documentos %.', _total_documentos;
                --RAISE NOTICE '_interop %.', _interop;
                --RAISE NOTICE '_total_rie %.', _total_rie;
                --RAISE NOTICE '_no_interop %.', _no_interop;
                --RAISE NOTICE '_total_elec %.', _total_elec;

                case 
                    -- Interopera electrónicamente a través de la RIE
                    when (_total_documentos > 0) and (_total_documentos = _total_rie) then _result := 4;
                    -- Interopera electrónicamente
                    when (_total_documentos > 0) and (_total_elec > 0) and (_total_documentos = _interop) then _result := 3;
                    -- Interoperabilidad electrónica parcial
                    when (_total_documentos > 0) and (_interop > 0) and (_total_documentos > _interop) then _result := 2;
                    -- No interopera electrónicamente
                    --when (_total_documentos > 0) and (_total_documentos = _no_interop) then _result := 1;
                    else _result := 1;
                end case;
            
                return _result;

            else
                return 404;
            end if;

        exception
            WHEN NO_DATA_FOUND THEN
                RAISE NOTICE 'Error: No se encontraron datos para el procedimiento ID %.', id_procedimiento;
                RETURN 404; -- O el código de error que prefieras
            WHEN TOO_MANY_ROWS THEN
                RAISE NOTICE 'Error: Se encontró más de un registro para el procedimiento ID % en f_nomina_diagnostico.', id_procedimiento;
                RETURN 500;
            WHEN OTHERS THEN
                -- Captura cualquier otro error no especificado
                RAISE NOTICE 'Error inesperado en cpat.f_estado_interop para ID %: SQLSTATE % - %', id_procedimiento, SQLSTATE, SQLERRM;
                RETURN 500;
        END;
        $function$
"""

F_ESTADO_NOTIFICACIONES_RES = r"""
CREATE OR REPLACE FUNCTION public.f_estado_notificaciones_res(id_procedimiento integer)
 RETURNS integer
 LANGUAGE plpgsql
AS $function$
        declare
            _procedimiento RECORD;
            _respuestas RECORD;
            _itsql varchar := '';
            _result integer := 2;
            _evalua integer := 0;
            cursor1 refcursor;
        
            /* Ejemplo de como invocar la función */
            -- select * from cpat.f_estado_notificaciones(11179)
        begin
            SET datestyle='ISO, DMY';
        
            select * from cpat.procedimiento_administrativo where id = id_procedimiento 
            into _procedimiento;

            if _procedimiento.id > 0 then

                _itsql = 'select * from cpat.respuestas r where id_pregunta in (35,37,73,74) and r.id_procedimiento = ' || _procedimiento.id || ' order by id_pregunta';

                open cursor1 for execute _itsql;
                fetch cursor1 into _respuestas;
                while found loop

                    if (_respuestas.id_pregunta = 35) then
                        if (_respuestas.id_alternativa = 126) then
                            _evalua := 1;
                        else
                            _result := 0;
                        end if;
                    end if;

                    if (_evalua = 1) then
                        if (_respuestas.id_alternativa in (131,201,202)) then
                            _result := 1;
                        end if;
                    end if;

                fetch cursor1 into _respuestas;
                end loop;
                close cursor1;
            
                return _result;

            else
                return 404;
            end if;

        exception
            WHEN NO_DATA_FOUND THEN
                RAISE NOTICE 'Error: No se encontraron datos para el procedimiento ID %.', id_procedimiento;
                RETURN 404; -- O el código de error que prefieras
            WHEN TOO_MANY_ROWS THEN
                RAISE NOTICE 'Error: Se encontró más de un registro para el procedimiento ID % en f_nomina_diagnostico.', id_procedimiento;
                RETURN 500;
            WHEN OTHERS THEN
                -- Captura cualquier otro error no especificado
                RAISE NOTICE 'Error inesperado en cpat.f_estado_notificaciones para ID %: SQLSTATE % - %', id_procedimiento, SQLSTATE, SQLERRM;
                RETURN 500;
        END;
        $function$
"""

F_ESTADO_TRANSACCIONES_RES = r"""
CREATE OR REPLACE FUNCTION public.f_estado_transacciones_res(_id_procedimiento integer, _anio integer)
 RETURNS integer
 LANGUAGE plpgsql
AS $function$
declare
    _procedimiento RECORD;
    _cantidad RECORD;
    _itsql varchar := '';
    _result integer := 1;
    cursor1 refcursor;
 
    /* Ejemplo de como invocar la función */
    -- select * from cpat.f_estado_transacciones(62900,2024)
begin
    SET datestyle='ISO, DMY';
 
    select pa.*,
        (select r.id_alternativa from cpat.respuestas r where r.id_procedimiento = pa.id and r.id_pregunta = 42 limit 1) as id_alternativa
    from cpat.procedimiento_administrativo pa where id = _id_procedimiento into _procedimiento;

    if _procedimiento.id > 0 then

        _itsql = 'select anio, cantidad from cpat.transacciones t where t.id_procedimiento = ' || _procedimiento.id || ' and anio = ' || _anio;

		--RAISE NOTICE '_itsql %', _itsql;

        open cursor1 for execute _itsql;
        fetch cursor1 into _cantidad;
        while found loop

			-- 1 'No informa transacciones';
			-- 2 'Declara no tener información';
			-- 3 'Sin demanda';
			-- 4 'Informa transacciones';
			if (_cantidad.cantidad < 0) and (_result = 1) then
				-- Declara no tener información
				_result := 2;
			elsif (_cantidad.cantidad = 0) and (_result in (1,2)) THEN
				-- Sin demanda
				_result := 3;
			elsif _cantidad.cantidad > 0 THEN
				-- Informa transacciones
				_result := 4;
			end if;

        fetch cursor1 into _cantidad;
        end loop;
        close cursor1;
     
        return _result;

    else
        return 404;
    end if;

exception
    WHEN NO_DATA_FOUND THEN
        RAISE NOTICE 'Error: No se encontraron datos para el procedimiento ID %.', id_procedimiento;
        RETURN 404; -- O el código de error que prefieras
    WHEN TOO_MANY_ROWS THEN
        RAISE NOTICE 'Error: Se encontró más de un registro para el procedimiento ID % en f_nomina_diagnostico.', id_procedimiento;
        RETURN 500;
    WHEN OTHERS THEN
        -- Captura cualquier otro error no especificado
        RAISE NOTICE 'Error inesperado en cpat.f_estado_transacciones para ID %: SQLSTATE % - %', id_procedimiento, SQLSTATE, SQLERRM;
        RETURN 500;
END;
$function$
"""

F_MARCO_NORMATIVO_RES = r"""
CREATE OR REPLACE FUNCTION public.f_marco_normativo_res(text[])
 RETURNS SETOF cpat.t_marco_normativo
 LANGUAGE plpgsql
AS $function$
declare
    varReturn cpat.t_marco_normativo;
    _procedimiento RECORD;
    _validado_autoridad boolean;
    _datos alias for $1;
    _inssql varchar := '';
    cursor1 refcursor;

    -- Parametros
    --   1 = Nivel central/Municipios (0/1)
    --   2 = id_institucion
    /* Ejemplo de como invocar la función */
	--ejecucion general
    -- select * from cpat.f_marco_normativo(array['','','']);
    --ejecucion nivel central
    -- select * from cpat.f_marco_normativo(array['0','','']);
    -- ejecucion municipal
    -- select * from cpat.f_marco_normativo(array['1','','']);
    -- ejecucion por institucion
    -- select * from cpat.f_marco_normativo(array['','129','']);
    -- ejecucion por procedimiento
    -- select * from cpat.f_marco_normativo(array['','','653']);


    --DROP TYPE cpat.t_marco_normativo;
    /*
    CREATE TYPE cpat.t_marco_normativo AS (
		codigo_procedimiento varchar(30),
		nombre_proceso_administrativo text,
		otra_fuente varchar(30),
		tipo_fuente text,
		nombre_fuente text,
		url_fuente text,
		estado_procedimiento text,
		id_procedimiento int4,
		codigo_rnt varchar(30),
		codigo_institucion varchar(30),
		nombre_institucion text,
		region varchar(100),
		validado_autoridad varchar(10),
		tipo_registro text,
		grupo_ltd varchar(50),
		tipo_institucion varchar(50),
		clasificacion_bid varchar(10),
		afecta_ltd varchar(10),
		seguimiento_ltd text
	);
    */

begin
    SET datestyle='ISO, DMY';

    _inssql = 'select
            ic.id as institucion_id,
            ic.codigo,
            ic.descripcion as institucion,
            ic.grupo_ltd,
			ic.afecta_ley_21180,
			ic.seguimiento_ltd,
			ic.clasificacion_bid,
			ic.tipo,
            pa.codigo_procedimiento,
            pa.tipo_procedimiento,
            pa.nombre_proceso_administrativo,
            pa.estado,
            r.id_procedimiento,
            r.indice,
            pa.codigo_rnt,
            ic.region,
            (select r1.id_alternativa from cpat.respuestas r1 where r1.id_pregunta = 11 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) as otra_fuente_id,
            (select split_part(r1.texto_libre,''||'',1) from cpat.respuestas r1 where r1.id_pregunta = 11 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) as otra_fuente_text,
            (select split_part(r2.texto_libre,''||'',1) from cpat.respuestas r2 where r2.id_pregunta = 12 and r.id_procedimiento = r2.id_procedimiento and r.indice = r2.indice order by fecha_creacion desc limit 1) as tipo_fuente_text,
            (select split_part(r3.texto_libre,''||'',1) from cpat.respuestas r3 where r3.id_pregunta = 13 and r.id_procedimiento = r3.id_procedimiento and r.indice = r3.indice order by fecha_creacion desc limit 1) as nombre_fuente_text,
            (select split_part(r4.texto_libre,''||'',1) from cpat.respuestas r4 where r4.id_pregunta = 65 and r.id_procedimiento = r4.id_procedimiento and r.indice = r4.indice order by fecha_creacion desc limit 1) as url_fuente_text
            from cpat.respuestas r
        left join cpat.procedimiento_administrativo pa on r.id_procedimiento = pa.id
        left join cpat.instituciones ic on pa.id_institucion = ic.id
        where pa.activo = true';

    if(length(_datos[3]) > 0) then
        if(_datos[3]::integer > 0) then
            _inssql = _inssql || ' and pa.id = ' || _datos[3]::integer;
        end if;
	elsif(length(_datos[2]) > 0) then
        --raise notice 'Reporte de institucion';
        _inssql = _inssql || ' and ic.id = ' || _datos[2]::integer;
    elsif(length(_datos[1]) > 0) then
        if(_datos[1]::integer = 0) then
            --raise notice 'Reporte de Nivel Central';
            _inssql = _inssql || ' and LOWER(ic.tipo) not in (''mun'',''municipalidad'')';
        else
            --raise notice 'Reporte de Municipios';
            _inssql = _inssql || ' and LOWER(ic.tipo) in (''mun'',''municipalidad'')';
        end if;
    end if;

    _inssql = _inssql || ' and r.id_pregunta in (11,12,13,65) and
        (select r1.id_alternativa from cpat.respuestas r1 where r1.id_pregunta = 11 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) = 52
        group by
            ic.id,
            ic.codigo,
            ic.descripcion,
            ic.grupo_ltd,
			ic.afecta_ley_21180,
			ic.seguimiento_ltd,
			ic.clasificacion_bid,
			ic.tipo,
            pa.codigo_procedimiento,
            pa.tipo_procedimiento,
            pa.nombre_proceso_administrativo,
            pa.estado,
            r.id_procedimiento,
            r.indice,
            pa.codigo_rnt,
            ic.region
        order by
            r.id_procedimiento';

    open cursor1 for execute _inssql;
    fetch cursor1 into _procedimiento;
    while found loop

        varReturn := null;
        --raise notice 'id_alternativa: %',_procedimiento.otra_fuente_id;
        if(_procedimiento.otra_fuente_id = 52) then

            varReturn.codigo_procedimiento := _procedimiento.codigo_procedimiento;
            varReturn.nombre_proceso_administrativo := _procedimiento.nombre_proceso_administrativo;
            varReturn.otra_fuente := _procedimiento.otra_fuente_text;
            varReturn.tipo_fuente := _procedimiento.tipo_fuente_text;
            varReturn.nombre_fuente := _procedimiento.nombre_fuente_text;
            varReturn.url_fuente := _procedimiento.url_fuente_text;
            varReturn.estado_procedimiento := _procedimiento.estado;
            varReturn.id_procedimiento := _procedimiento.id_procedimiento;
            varReturn.codigo_rnt := _procedimiento.codigo_rnt;
            varReturn.codigo_institucion := _procedimiento.codigo;
            varReturn.nombre_institucion := _procedimiento.institucion;
            varReturn.region := _procedimiento.region;
            varReturn.grupo_ltd := _procedimiento.grupo_ltd;

            case
                when _procedimiento.clasificacion_bid is true then varReturn.clasificacion_bid := 'Sí';
                else varReturn.clasificacion_bid := null;
            end case;

            case
                when _procedimiento.afecta_ley_21180 = '0' then varReturn.afecta_ltd := 'No';
                when _procedimiento.afecta_ley_21180 = '1' then varReturn.afecta_ltd := 'Sí';
                else varReturn.afecta_ltd := null;
            end case;

            case
                when _procedimiento.seguimiento_ltd = '0' then varReturn.seguimiento_ltd := 'No';
                when _procedimiento.seguimiento_ltd = '1' then varReturn.seguimiento_ltd := 'Sí';
                when _procedimiento.seguimiento_ltd = '2' then varReturn.seguimiento_ltd := 'Sí, Seguimiento Corfo';
                when _procedimiento.seguimiento_ltd = '3' then varReturn.seguimiento_ltd := 'Sí, Seguimiento Hospitales';
				when _procedimiento.seguimiento_ltd = '4' then varReturn.seguimiento_ltd := 'Sí, Voluntario';
                else varReturn.seguimiento_ltd := null;
            end case;

            /* tipo de registro */
            case
                WHEN _procedimiento.tipo_procedimiento = 'PA' THEN varReturn.tipo_registro := 'Procedimiento administrativo de función común';
                WHEN _procedimiento.tipo_procedimiento = 'PT' THEN varReturn.tipo_registro := 'Procedimiento administrativo de función específica';
                WHEN _procedimiento.tipo_procedimiento = 'TR' THEN varReturn.tipo_registro := 'Otra Tramitación';
                else null;
            end case;

            /* validación de autoridad */
            select * from cpat.f_detecta_cierre(_procedimiento.institucion_id,3) into _validado_autoridad;
            case
                when _validado_autoridad is true then varReturn.validado_autoridad := 'Sí';
                else varReturn.validado_autoridad := null;
            end case;

            case
                when LOWER(_procedimiento.tipo) in ('mun','municipalidad') then varReturn.tipo_institucion := 'Municipalidad';
                else varReturn.tipo_institucion := 'Nivel central';
            end case;

            return next varReturn;

        end if;

    fetch cursor1 into _procedimiento;
    end loop;
    close cursor1;

exception
    when others then
    _inssql = 'Error grave f_marco_normativo: ' || SQLERRM || ';';
    raise notice '%', _inssql::text;

    return next varReturn;
end;
$function$
"""

F_NOMINA_PA_RES = r"""
CREATE OR REPLACE FUNCTION public.f_nomina_pa_res(text[])
 RETURNS SETOF cpat.t_nomina_pa
 LANGUAGE plpgsql
AS $function$
declare
    varReturn cpat.t_nomina_pa;
    _procedimiento RECORD;
    _respuestas RECORD;
    _periodo_actual RECORD;
    _periodo_anterior RECORD;
    _estado_actual RECORD;
    _estado_anterior RECORD;
    _tipo_moneda_monto RECORD;
    _datos alias for $1;
    _inssql varchar := '';
    _ressql varchar := '';
    _perisql varchar := '';
    cursor1 refcursor;
    cursor2 refcursor;
    state text;
    _validado_ctd boolean;
    _validado_autoridad boolean;
    _estado_interop int4;
    _estado_notificacion int4;
    _trx_notificacion int4;
	_ministerio RECORD;

    -- Parametros
    --   1 = Nivel central/Municipios (0/1)
    --   2 = id_institucion
    --   3 = id_procedimiento
    /* Ejemplo de como invocar la función */
    /* ejecucion general */
    -- select * from cpat.f_nomina_pa(array['','','']);
    /* ejecucion nivel central */
    -- select * from cpat.f_nomina_pa(array['0','','']);
    /* ejecucion municipal */
    -- select * from cpat.f_nomina_pa(array['1','','']);
    /* ejecucion por institucion */
    -- select * from cpat.f_nomina_pa(array['','39','']);
    /* ejecucion por procedimiento */
    -- select * from cpat.f_nomina_pa(array['','','3033']);
    /*
	CREATE TYPE cpat.t_nomina_pa AS (
		codigo_ministerio varchar(50),
		ministerio text,
		codigo_institucion varchar(50),
		nombre_institucion text,
		indicador_transformacion_digital varchar(50),
		tipo_institucion varchar(50),
		detalle_tipo_institucion varchar(50),
		grupo_ltd varchar(50),
		sigla varchar(20),
		region varchar(200),
		tipologia_subdere varchar(50),
		validado_autoridad varchar(10),
		validado_ctd varchar(10),
		clasificacion_bid varchar(10),
		afecta_ltd varchar(10),
		seguimiento_ltd text,
		id_registro int4,
		codigo_registro varchar(50),
		nombre_registro text,
		tipo_registro text,
		soporte_electronico varchar(10),
		id_institucion int4,
		activo bool,
		estado_registro text,
		descripcion_registro text,
		codigo_rnt varchar(50),
		area_responsable text,
		cargo_responsable text,
		tipo_inicio text,
		acto_inicio text,
		acto_termino text,
		producto text,
		numero_ley text,
		url_ley text,
		otras_fuentes varchar(50),
		tipo_fuentenormativa text,
		pago_asociado varchar(50),
		tipo_moneda_monto text,
		tipo_usuario text,
		segmento_usuarios text,
		disponibilidad text,
		nivel_digitalizacion varchar(50),
		fecha_digitalizacion text,
		canal_digital varchar(10),
		canal_presencial varchar(10),
		canal_telefonico varchar(10),
		canal_autoatencion varchar(10),
		canal_transaccional_digital varchar(10),
		canal_transaccional_presencial varchar(10),
		canal_transaccional_telefonico varchar(10),
		canal_transaccional_autoatencion varchar(10),
		tipo_expediente varchar(80),
		acceso_expediente text,
		url_inicio text,
		ficha_chileatiende varchar(10),
		url_ficha_chileatiende text,
		numero_plataformas_electronicas varchar(10),
		alcance_plataformas_electronicas text,
		plataforma_simple_saas varchar(10),
		plataforma_simple_onpremise varchar(10),
		plataforma_oae_interno varchar(10),
		plataforma_oae_externo varchar(10),
		plataforma_transversales varchar(10),
		autenticacion_no_utiliza varchar(10),
		autenticacion_claveunica varchar(10),
		autenticacion_clave_tributaria varchar(10),
		autenticacion_mecanismo_propio varchar(10),
		autenticacion_mecanismo_propio_aprobado varchar(10),
		autenticacion_no_requiere varchar(10),
		autenticacion_funcionarios text,
		firma_electronica text,
		notificaciones varchar(10),
		etapa_inicio varchar(10),
		etapa_instruccion varchar(10),
		etapa_finalizacion varchar(10),
		medio_iniciacion text,
		medio_instruccion text,
		medio_finalizacion text,
		medio_comunicaciones text,
		medio_comunicaciones_personales text,
		datos_documentos_en_oae varchar(10),
		datos_documentos_en_oae_medio text,
		documento_notarial varchar(10),
		documento_notarial_nombre text,
		medio_comunicaciones_oficiales_oae text,
		observaciones text,
		programa_social_relacionado text,
		inicio_solicitud text,
		fecha_creacion text,
		fecha_actualizacion text,
		fecha_eliminacion text,
		estado_interop_id int4,
		estado_interop text,
		estado_notificacion_id int4,
		estado_notificacion text,
		utiliza_notificador varchar(10),
		trx_notificacion int4,
		exp_elect_digi_doc varchar(10),
		exp_elect_repo_doc varchar(10),
		exp_elect_meta_doc varchar(10),
		exp_elect_meta_exp varchar(10),
		exp_elect_gestor_exp varchar(10),
		exp_elect_traza_exp varchar(10),
		exp_elect_no_estd varchar(10),
		exp_elect_no_info varchar(10)
	);
    */
    begin
        SET datestyle='ISO, DMY';

        --raise notice 'datos %',_datos[1];
        --raise notice 'datos %',_datos[2];

        _inssql = 'select
                ic.codigo,
                ic.descripcion as nombre_institucion,
                ic.tipo,
                ic.sigla,
                ic.grupo_ltd,
                ic.region,
                ic.tipologia_subdere,
                ic.indicador_transformacion_digital,
				ic.afecta_ley_21180,
				ic.seguimiento_ltd,
				ic.clasificacion_bid,
                pa.id,
                pa.codigo_procedimiento,
                pa.nombre_proceso_administrativo,
                pa.tipo_procedimiento,
                pa.id_institucion,
                pa.activo,
                pa.estado,
                pa.descripcion,
                pa.codigo_rnt,
                pa.digital,
                pa.fecha_creacion,
                pa.fecha_actualizacion,
                pa.fecha_eliminacion,
				ic.ministerio_seguimiento
            from cpat.procedimiento_administrativo pa
            left join cpat.instituciones ic on pa.id_institucion = ic.id
            where pa.activo = true';

        if((length(_datos[3])) > 0 and (_datos[3]::integer > 0)) then
            _inssql = _inssql || ' and pa.id = ' || _datos[3]::integer;
        elsif(length(_datos[2]) > 0) then
            --raise notice 'Reporte de institucion';
            _inssql = _inssql || ' and ic.id = ' || _datos[2]::integer;
        elsif(length(_datos[1]) > 0) then
            --raise notice 'Reporte de admin';
            if(_datos[1]::integer = 0) then
                --raise notice 'Reporte de Nivel Central';
                _inssql = _inssql || ' and LOWER(ic.tipo) not in (''mun'',''municipalidad'')';
            else
                --raise notice 'Reporte de Municipios';
                _inssql = _inssql || ' and LOWER(ic.tipo) in (''mun'',''municipalidad'')';
            end if;
        end if;

        _inssql = _inssql || ' order by pa.id asc';

        --raise notice '_inssql %', _inssql;

        -- Se busca periodo activo o ultimo periodo de actualización cerrado
        if((select count(1) from cpat.periodos p where p.fecha_inicio < now() and p.fecha_fin > now()) = 0) then
            select * from cpat.periodos p where p.fecha_fin < now() order by p.id desc limit 1 into _periodo_actual;
        else
            select * from cpat.periodos p where p.fecha_inicio < now() and p.fecha_fin > now() into _periodo_actual;
        end if;

        select * from cpat.periodos p where p.id < _periodo_actual.id order by id desc limit 1 into _periodo_anterior;

        open cursor1 for execute _inssql;
        fetch cursor1 into _procedimiento;
        while found loop

            varReturn := null;

			IF _procedimiento.ministerio_seguimiento ~ '^[0-9]+$' THEN
				select m.codigo, m.descripcion from cpat.instituciones m where m.id = _procedimiento.ministerio_seguimiento::int into _ministerio;

	        	varReturn.codigo_ministerio := _ministerio.codigo;
	        	varReturn.ministerio := _ministerio.descripcion;
			END IF;

            case
                    -- Tipo de procedimiento
                WHEN _procedimiento.tipo_procedimiento = 'PA' THEN varReturn.tipo_registro := 'Procedimiento administrativo de función común';
                WHEN _procedimiento.tipo_procedimiento = 'PT' THEN varReturn.tipo_registro := 'Procedimiento administrativo de función específica';
                WHEN _procedimiento.tipo_procedimiento = 'TR' THEN varReturn.tipo_registro := 'Otra Tramitación';
                else null;
            end case;

            case
                    -- Soporte electronico
                WHEN _procedimiento.digital is true THEN varReturn.soporte_electronico := 'sí';
                else null;
            end case;

            case
                when _procedimiento.indicador_transformacion_digital is true then varReturn.indicador_transformacion_digital := 'Sí';
                else varReturn.indicador_transformacion_digital := null;
            end case;

            case
                when LOWER(_procedimiento.tipo) in ('mun','municipalidad') then varReturn.tipo_institucion := 'Municipalidad';
                else varReturn.tipo_institucion := 'Nivel central';
            end case;

            select * from cpat.f_detecta_cierre(_procedimiento.id_institucion,2) into _validado_ctd;
            case
                when _validado_ctd is true then varReturn.validado_ctd := 'Sí';
                else varReturn.validado_ctd := null;
            end case;

            select * from cpat.f_detecta_cierre(_procedimiento.id_institucion,3) into _validado_autoridad;
            case
                when _validado_autoridad is true then varReturn.validado_autoridad := 'Sí';
                else varReturn.validado_autoridad := null;
            end case;

            varReturn.codigo_institucion := _procedimiento.codigo;
            varReturn.nombre_institucion := _procedimiento.nombre_institucion;
            varReturn.detalle_tipo_institucion := _procedimiento.tipo;
            varReturn.grupo_ltd := _procedimiento.grupo_ltd;
            varReturn.region := _procedimiento.region;
            varReturn.sigla := _procedimiento.sigla;
            varReturn.tipologia_subdere := _procedimiento.tipologia_subdere;
            varReturn.id_registro := _procedimiento.id;
            varReturn.codigo_registro := _procedimiento.codigo_procedimiento;
            varReturn.nombre_registro := _procedimiento.nombre_proceso_administrativo;
            varReturn.id_institucion := _procedimiento.id_institucion;
            varReturn.activo := _procedimiento.activo;
            varReturn.estado_registro := _procedimiento.estado;
            varReturn.descripcion_registro := _procedimiento.descripcion;
            varReturn.codigo_rnt := _procedimiento.codigo_rnt;

            case
                when _procedimiento.clasificacion_bid is true then varReturn.clasificacion_bid := 'Sí';
                else varReturn.clasificacion_bid := null;
            end case;

            case
                when _procedimiento.afecta_ley_21180 = '0' then varReturn.afecta_ltd := 'No';
                when _procedimiento.afecta_ley_21180 = '1' then varReturn.afecta_ltd := 'Sí';
                else varReturn.afecta_ltd := null;
            end case;

            case
                when _procedimiento.seguimiento_ltd = '0' then varReturn.seguimiento_ltd := 'No';
                when _procedimiento.seguimiento_ltd = '1' then varReturn.seguimiento_ltd := 'Sí';
                when _procedimiento.seguimiento_ltd = '2' then varReturn.seguimiento_ltd := 'Sí, Seguimiento Corfo';
                when _procedimiento.seguimiento_ltd = '3' then varReturn.seguimiento_ltd := 'Sí, Seguimiento Hospitales';
				when _procedimiento.seguimiento_ltd = '4' then varReturn.seguimiento_ltd := 'Sí, Voluntario';
                else varReturn.seguimiento_ltd := null;
            end case;

            select * from cpat.f_estado_interop(_procedimiento.id) into _estado_interop;

            varReturn.estado_interop_id := _estado_interop;
            case
                -- Estado interop
                WHEN _estado_interop = 4 THEN varReturn.estado_interop := 'Interopera electrónicamente a través de la RIE';
                WHEN _estado_interop = 3 THEN varReturn.estado_interop := 'Interopera electrónicamente';
                WHEN _estado_interop = 2 THEN varReturn.estado_interop := 'Interoperabilidad electrónica parcial';
                WHEN _estado_interop = 1 THEN varReturn.estado_interop := 'No interopera electrónicamente';
                else varReturn.estado_interop := null;
            end case;

            select * from cpat.f_estado_notificaciones(_procedimiento.id) into _estado_notificacion;

            varReturn.estado_notificacion_id := _estado_notificacion;
            case
                -- Estado notificación
                WHEN _estado_notificacion = 2 THEN varReturn.estado_notificacion := 'Medios electrónicos';
                WHEN _estado_notificacion = 1 THEN varReturn.estado_notificacion := 'Medios físicos';
                else varReturn.estado_notificacion := null;
            end case;

            select sum(cantidad_trx) from cpat.procedimientos_integraciones where id_procedimiento = _procedimiento.id
            into _trx_notificacion;

            varReturn.trx_notificacion := _trx_notificacion;
            case
                -- Notifica mediante notificador
                WHEN _trx_notificacion > 0 THEN varReturn.utiliza_notificador := 'Sí';
                ELSE varReturn.utiliza_notificador := null;
            end case;

            _ressql = 'select
                r.id_pregunta,
                r.id_alternativa,
                r.id_procedimiento,
                r.texto_libre,
                a.labels
            FROM cpat.respuestas r
            join cpat.preguntas p on r.id_pregunta = p.id_pregunta
            join cpat.alternativas a on r.id_alternativa = a.id_alternativa
            where r.id_procedimiento = '|| _procedimiento.id ||
            ' order by p.secuencia asc';

            open cursor2 for execute _ressql;
            fetch cursor2 into _respuestas;
            while found loop

                -- raise notice 'respuestas: %',_respuestas;

                case
                    -- 4 Área responsable
                    WHEN _respuestas.id_pregunta = 4 THEN varReturn.area_responsable := _respuestas.labels;

                    -- 5 Cargo del o la responsable
                    WHEN _respuestas.id_pregunta = 5 THEN varReturn.cargo_responsable := _respuestas.texto_libre;

                    -- 6 Tipo de inicio
                    WHEN _respuestas.id_pregunta = 6 THEN varReturn.tipo_inicio := _respuestas.labels;

                    -- 68 Acto de inicio
                    WHEN _respuestas.id_pregunta = 68 THEN varReturn.acto_inicio := _respuestas.texto_libre;

                    -- 69 Acto de término
                    WHEN _respuestas.id_pregunta = 69 THEN varReturn.acto_termino := _respuestas.texto_libre;

                    -- 8 Producto institucional relacionado
                    WHEN _respuestas.id_pregunta = 8 THEN varReturn.producto := _respuestas.labels;

                    -- 9 Número Ley
                    WHEN _respuestas.id_pregunta = 9 THEN varReturn.numero_ley := _respuestas.texto_libre;

                    -- 10   URL de la Ley en LeyChile (Biblioteca del Congreso Nacional de Chile)
                    WHEN _respuestas.id_pregunta = 10 THEN varReturn.url_ley := _respuestas.texto_libre;

                    -- 11 Otras fuentes normativas
                    WHEN _respuestas.id_pregunta = 11 THEN varReturn.otras_fuentes := _respuestas.labels;

                    -- 12   Tipo de fuente(s) normativa(s)
                    WHEN _respuestas.id_pregunta = 12 THEN varReturn.tipo_fuentenormativa := split_part(_respuestas.texto_libre,'||',1);

                    -- 15   Pago asociado
                    WHEN _respuestas.id_pregunta = 15 THEN varReturn.pago_asociado := _respuestas.labels;

                    /*
                    -- 16   Tipo de moneda para realizar pago
                    WHEN _respuestas.id_pregunta = 16 THEN varReturn.tipo_moneda := _respuestas.texto_libre;

                    -- 17   Monto a pagar
                    WHEN _respuestas.id_pregunta = 17 THEN varReturn.monto := split_part(_respuestas.texto_libre,'||',1);
                    */
                    -- 18   Tipo de usuario(a)
                    WHEN _respuestas.id_pregunta = 18 THEN varReturn.tipo_usuario := _respuestas.labels;

                    -- 19   Segmento de usuarios(as)
                    WHEN _respuestas.id_pregunta = 19 THEN varReturn.segmento_usuarios := _respuestas.labels;
                    /*
                    -- 20   Relación con el Registro Social de Hogares (RSH) y/o con el Registro de Información Social (RIS) para la selección de sus usuarios
                    WHEN _respuestas.id_pregunta = 20 THEN varReturn.relacion_rsh := _respuestas.texto_libre;
                    */
                    -- 105  Disponibilidad para su realización
                    WHEN _respuestas.id_pregunta = 105 THEN varReturn.disponibilidad := _respuestas.labels;

                    -- 23   Nivel de digitalización
                    WHEN _respuestas.id_pregunta = 23 THEN varReturn.nivel_digitalizacion := _respuestas.labels;
                    -- 24   Fecha de digitalización
                    WHEN _respuestas.id_pregunta = 24 THEN varReturn.fecha_digitalizacion := _respuestas.texto_libre;

                    /*
                    -- 26   Canal(es) disponible(s) de atención
                    WHEN _respuestas.id_pregunta = 26 then
                        case
                            -- 94   Canal digital
                            WHEN _respuestas.id_alternativa = 94 THEN varReturn.canal_digital := 'Sí';
                            -- 95   Canal presencial
                            WHEN _respuestas.id_alternativa = 95 THEN varReturn.canal_presencial := 'Sí';
                            -- 96   Canal telefónico
                            WHEN _respuestas.id_alternativa = 96 THEN varReturn.canal_telefonico := 'Sí';
                            -- 97   Módulos de autoatención
                            WHEN _respuestas.id_alternativa = 97 THEN varReturn.canal_autoatencion := 'Sí';
                            else null;
                        end case;
                    */
                    -- 27   Canal(es) transaccional(es)
                    WHEN _respuestas.id_pregunta = 27 then
                        case
                            -- 98   Canal digital
                            WHEN _respuestas.id_alternativa = 98 THEN varReturn.canal_transaccional_digital := 'Sí';
                            -- 99   Canal presencial
                            WHEN _respuestas.id_alternativa = 99 THEN varReturn.canal_transaccional_presencial := 'Sí';
                            -- 100  Canal telefónico
                            WHEN _respuestas.id_alternativa = 100 THEN varReturn.canal_transaccional_telefonico := 'Sí';
                            -- 101  Módulos de autoatención
                            WHEN _respuestas.id_alternativa = 101 THEN varReturn.canal_transaccional_autoatencion := 'Sí';
                            else null;
                        end case;

                    -- 28   Tipo de expediente
                    WHEN _respuestas.id_pregunta = 28 THEN varReturn.tipo_expediente := _respuestas.labels;

                    -- 29   Acceso al expediente electrónico por parte de los(as) interesados(as)
                    WHEN _respuestas.id_pregunta = 29 THEN varReturn.acceso_expediente := _respuestas.labels;

                    -- 62   URL del inicio
                    WHEN _respuestas.id_pregunta = 62 THEN varReturn.url_inicio := _respuestas.texto_libre;

                    -- 63   Ficha ChileAtiende relacionada
                    WHEN _respuestas.id_pregunta = 63 THEN varReturn.ficha_chileAtiende := _respuestas.labels;

                    -- 72   URL de ficha ChileAtiende
                    WHEN _respuestas.id_pregunta = 72 THEN varReturn.url_ficha_chileAtiende := _respuestas.texto_libre;

                    -- 30   Número de plataformas electrónicas que intervienen en el soporte electrónico
                    WHEN _respuestas.id_pregunta = 30 THEN varReturn.numero_plataformas_electronicas := _respuestas.texto_libre;

                    -- 32   Alcance de las plataformas electrónicas que soportan el registro
                    WHEN _respuestas.id_pregunta = 32 THEN varReturn.alcance_plataformas_electronicas := _respuestas.labels;

                    -- 100  Plataforma o sistema utilizado para la digitalización
                    WHEN _respuestas.id_pregunta = 100 THEN
                        case
                            -- 241  SIMPLE con modalidad Saas (como servicio dispuesto por DGD)
                            WHEN _respuestas.id_alternativa = 241 THEN varReturn.plataforma_simple_saas := 'Sí';
                            -- 242  SIMPLE con modalidad On premise (instalación local o servidores propios)
                            WHEN _respuestas.id_alternativa = 242 THEN varReturn.plataforma_simple_onpremise := 'Sí';
                            -- 243  Plataformas desarrolladas por la misma institución (equipo propio de la institución)
                            WHEN _respuestas.id_alternativa = 243 THEN varReturn.plataforma_oae_interno := 'Sí';
                            -- 244  Plataformas desarrolladas por la misma institución (provisto externamente)
                            WHEN _respuestas.id_alternativa = 244 THEN varReturn.plataforma_oae_externo := 'Sí';
                            -- 245  Plataformas transversales provistas por el Estado
                            WHEN _respuestas.id_alternativa = 245 THEN varReturn.plataforma_transversales := 'Sí';
                            else null;
                        end case;

                    -- 33   Mecanismo de autenticación digital
                    WHEN _respuestas.id_pregunta = 33 then
                        case
                            -- 117  No utiliza mecanismo de autenticación
                            WHEN _respuestas.id_alternativa = 117 THEN varReturn.autenticacion_no_utiliza := 'Sí';
                            -- 118  Utiliza ClaveÚnica
                            WHEN _respuestas.id_alternativa = 118 THEN varReturn.autenticacion_claveunica := 'Sí';
                            -- 119  Utiliza Clave Tributaria
                            WHEN _respuestas.id_alternativa = 119 THEN varReturn.autenticacion_clave_tributaria := 'Sí';
                            -- 120  Utiliza un mecanismo de autenticación propio
                            WHEN _respuestas.id_alternativa = 120 THEN varReturn.autenticacion_mecanismo_propio := 'Sí';
                            -- 769	Utiliza un mecanismo de autenticación propio aprobado por SGD
                            WHEN _respuestas.id_alternativa = 769 THEN
                                varReturn.autenticacion_mecanismo_propio_aprobado := 'Sí';
                            -- 770	No se requiere autenticar digitalmente al usuario (este caso sólo aplica cuando se puede realizar digitalmente la transacción, pero no es obligatorio que un usuario se autentique, como en el caso de algunas denuncias anónimas)
                            WHEN _respuestas.id_alternativa = 770 THEN
                                varReturn.autenticacion_no_requiere := 'Sí';
                                else null;
                            end case;

                    -- 106 Mecanismo de autenticación digital para funcionarios
                    WHEN _respuestas.id_pregunta = 106 THEN varReturn.autenticacion_funcionarios := _respuestas.labels;

                    -- 34 Firma electrónica Avanzada
                    WHEN _respuestas.id_pregunta = 34 THEN varReturn.firma_electronica := _respuestas.labels;

                    -- 35 Notificación(es) practicada(s)
                    WHEN _respuestas.id_pregunta = 35 THEN varReturn.notificaciones := _respuestas.labels;

                    -- 36   Etapa en la que se practica(n) la(s) notificación(es)
                    WHEN _respuestas.id_pregunta = 36 then
                        case
                            -- 128  Etapa de inicio
                            WHEN _respuestas.id_alternativa = 128 THEN varReturn.etapa_inicio := 'Sí';
                            -- 129  Etapa de instrucción
                            WHEN _respuestas.id_alternativa = 129 THEN varReturn.etapa_instruccion := 'Sí';
                            -- 130  Etapa de finalización
                            WHEN _respuestas.id_alternativa = 130 THEN varReturn.etapa_finalizacion := 'Sí';
                            else varReturn.etapa_finalizacion := '';
                        end case;

                    -- 37   Medio utilizado para notificar en la etapa de iniciación
                    WHEN _respuestas.id_pregunta = 37 THEN varReturn.medio_iniciacion := _respuestas.labels;

                    -- 73   Medio utilizado para notificar en la etapa de instrucción
                    WHEN _respuestas.id_pregunta = 73 THEN varReturn.medio_instruccion := _respuestas.labels;

                    -- 74   Medio utilizado para notificar en la etapa de finalización
                    WHEN _respuestas.id_pregunta = 74 THEN varReturn.medio_finalizacion := _respuestas.labels;

                    -- 66   Medio utilizado para enviar comunicaciones
                    WHEN _respuestas.id_pregunta = 66 THEN varReturn.medio_comunicaciones := _respuestas.labels;

                    -- 67   Medio utilizado para enviar comunicaciones personales o de seguimiento
                    WHEN _respuestas.id_pregunta = 67 THEN varReturn.medio_comunicaciones_personales := _respuestas.labels;

                    -- 42   Dato, documentos(certificados) y/o expedientes en poder de otros órganos de la Administración del Estado
                    WHEN _respuestas.id_pregunta = 42 THEN varReturn.datos_documentos_en_oae := _respuestas.labels;

                    -- 43   Medio utilizado para obtener el dato, documento (certificado) y/o expediente
                    WHEN _respuestas.id_pregunta = 43 THEN varReturn.datos_documentos_en_oae_medio := _respuestas.labels;

                    -- 59   Documento(s) notarial(es)
                    WHEN _respuestas.id_pregunta = 59 THEN varReturn.documento_notarial := _respuestas.texto_libre;

                    -- 60   Nombre del documento notarial relacionado
                    WHEN _respuestas.id_pregunta = 60 THEN varReturn.documento_notarial_nombre := _respuestas.texto_libre;

                    -- 101  Medio utilizado para enviar comunicaciones oficiales entre órganos de la Administración del Estado
                    WHEN _respuestas.id_pregunta = 101 THEN varReturn.medio_comunicaciones_oficiales_oae := _respuestas.labels;

                    -- 61   Opcionalmente se puede dejar cualquier información considerada relevante sobre este registro
                    WHEN _respuestas.id_pregunta = 61 THEN varReturn.observaciones := _respuestas.texto_libre;

                    -- 109  Programa social relacionado
                    WHEN _respuestas.id_pregunta = 109 THEN varReturn.programa_social_relacionado := _respuestas.labels;

                    -- 107  Inicio de solicitud
                    WHEN _respuestas.id_pregunta = 107 THEN varReturn.inicio_solicitud := _respuestas.labels;

                    -- 110 Área responsable
                    WHEN _respuestas.id_pregunta = 110 then
                        case
                            -- 763	Cuenta con el protocolo de digitalización de documentos físicos
                            WHEN _respuestas.id_alternativa = 763 THEN
                                varReturn.exp_elect_digi_doc := 'Sí';
                            -- 764	Cuenta con un repositorio documental estandarizado
                            WHEN _respuestas.id_alternativa = 764 THEN
                                varReturn.exp_elect_repo_doc := 'Sí';
                            -- 765	Cuenta con metadatos para los documentos electrónicos
                            WHEN _respuestas.id_alternativa = 765 THEN
                                varReturn.exp_elect_meta_doc := 'Sí';
                            -- 766	Cuenta con metadatos para los expedientes electrónicos
                            WHEN _respuestas.id_alternativa = 766 THEN
                                varReturn.exp_elect_meta_exp := 'Sí';
                            -- 767	Cuenta con un gestor de expedientes habilitado
                            WHEN _respuestas.id_alternativa = 767 THEN
                                varReturn.exp_elect_gestor_exp := 'Sí';
                            -- 768	Cuenta con registro de trazabilidad del expediente electrónico
                            WHEN _respuestas.id_alternativa = 768 THEN
                                varReturn.exp_elect_traza_exp := 'Sí';
							-- 771	No cuento con estos estándares
							WHEN _respuestas.id_alternativa = 771 THEN
                                varReturn.exp_elect_no_estd := 'Sí';
							-- 772	No tengo información, el expediente electrónico es dispuesto por una plataforma transversal del Estado
							WHEN _respuestas.id_alternativa = 772 THEN
                                varReturn.exp_elect_no_info := 'Sí';
                            else null;
                        end case;

                    ELSE null;
                end case;


                -- 15   Pago asociado
                IF _respuestas.id_pregunta = 15 THEN
                    --166   En algunos casos
                    --62    No
                    --61    Sí
                    --_tipo_moneda_monto := null;
                    IF _respuestas.id_alternativa in (61,166) THEN

                        select array_to_string(
                            array_agg(
                                CONCAT(split_part(r.texto_libre,'||',1) , ' - ',
                                    (
                                        select split_part(r2.texto_libre,'||',1)
                                        from cpat.respuestas r2
                                        where r2.id_pregunta = 17 and r2.id_procedimiento = r.id_procedimiento and r.indice = r2.indice limit 1
                                    )
                                )
                            )
                        , '   |   ') as tipo_moneda_monto
                        from cpat.respuestas r where r.id_pregunta in (16) and r.id_procedimiento = _respuestas.id_procedimiento
                        into _tipo_moneda_monto;

                        varReturn.tipo_moneda_monto := _tipo_moneda_monto.tipo_moneda_monto;

                    END IF;
                END IF;

                varReturn.fecha_creacion := _procedimiento.fecha_creacion;
                varReturn.fecha_actualizacion := _procedimiento.fecha_actualizacion;
                varReturn.fecha_eliminacion := _procedimiento.fecha_eliminacion;

            fetch cursor2 into _respuestas;
            end loop;
            close cursor2;

            return next varReturn;
        fetch cursor1 into _procedimiento;
        end loop;
        close cursor1;
exception
    when others then
        _inssql = 'Error grave f_nomina_pa: ' || SQLERRM || ';';
        raise notice '%', _inssql::text;

        return next varReturn;
end;
$function$
"""

F_PA_ENVIA_NOTIFICACIONES_RES = r"""
CREATE OR REPLACE FUNCTION public.f_pa_envia_notificaciones_res(_oae_id integer, _tipo_notificacion integer, _tipo_registro character varying)
 RETURNS integer
 LANGUAGE plpgsql
AS $function$
    declare
        _pro RECORD;
		_res RECORD; 
        cursor1 refcursor;
		cursor2 refcursor;
		_count_t int4 := 0;
		_count_f int4 := 0;
        _pasql varchar := '';
		_resql varchar := '';
        _inssql varchar := '';
		_etapas varchar := '';
		_notificacion boolean :=false;
    	_notificacion37 boolean :=false;
    	_notificacion73 boolean :=false;
    	_notificacion74 boolean :=false;
		_evaluar_notificacion boolean :=false;
		_evaluar_notificacion37 boolean :=false;
    	_evaluar_notificacion73 boolean :=false;
    	_evaluar_notificacion74 boolean :=false;
		_estados varchar := '''Pendiente'',''Completado''';

    /* Ejemplo de como invocar la función */
	-- notificaciones fisicas
	-- select * from cpat.f_pa_envia_notificaciones(67,0,'PT');    
	-- notificaciones electronicas
	-- select * from cpat.f_pa_envia_notificaciones(67,1,'PT');
 
    begin
        SET datestyle='ISO, DMY';
		_notificacion := false;

		--raise notice '_estados: %', _estados;
		--raise notice '_oae_id: %', _oae_id;
		--raise notice '_tipo_notificacion: %', _tipo_notificacion;
		--raise notice '_tipo_registro: %', _tipo_registro;
    
        _pasql = 'select id from cpat.procedimiento_administrativo 
		where estado in (' || _estados || ') and activo is true 
		and id_institucion = ' || _oae_id || ' 
		and tipo_procedimiento = ''' || _tipo_registro || ''';';
           
		--raise notice '_pasql: %', _pasql;

        open cursor1 for execute _pasql;
        fetch cursor1 into _pro;
        while found loop
            
			_resql = 'select 
                r.id_pregunta,
				r.metadata, 
                r.id_alternativa, 
                r.id_procedimiento,
                r.texto_libre
            FROM cpat.respuestas r
            join cpat.preguntas p on r.id_pregunta = p.id_pregunta 
            where r.id_procedimiento = '|| _pro.id || ' 
			and r.id_pregunta in (35,36,37,73,74) 
			order by p.secuencia asc';

			--raise notice '_resql: %', _resql;

			_etapas := '';
	    	_notificacion37 := false;
	    	_notificacion73 := false;
	    	_notificacion74 := false;
			_evaluar_notificacion := false;
			_evaluar_notificacion37 := false;
	    	_evaluar_notificacion73 := false;
	    	_evaluar_notificacion74 := false;

			open cursor2 for execute _resql;
	        fetch cursor2 into _res;
	        while found loop
	
	            -- 35 Notificación(es) practicada(s)
	            if _res.id_pregunta = 35 then

	                --raise notice 'evaluando notificaciones';
	                -- 126	Sí
	                if _res.id_alternativa = 126 then
	                    --raise notice 'Sí, hay que evaluar notificaciones';
	                    _evaluar_notificacion = true;
	                end if;
	            
	                -- 127	No
	                if _res.id_alternativa = 127 then
	                    --raise notice 'No, pasa automaticamente notificaciones';
	                    _notificacion = true;
	                end if;
	        
	            end if;
	        
	            if (_evaluar_notificacion = true) and (_res.id_pregunta IN (36,37,73,74)) then
	                --raise notice 'Vine a evaluar las notificaciones %', _respuestas;
	            
	                -- 36 Etapa en la que se practica(n) la(s) notificación(es)
	                if _res.id_pregunta = 36 then
	                    --raise notice 'Vine a buscar etapas en pregunta 36';
	                    _etapas = _res.metadata::jsonb->>'id_alternativas_escogidas';
	                end if;
	                         
	                --128	Etapa de inicio (Se evalua etapa de inicio)
	                if _etapas ilike '%128%' then
	                    --raise notice 'Entro en etapa de inicio: %', _etapas;
	                    --37	Medio utilizado para notificar en la etapa de iniciación
	                        -- 131	Sólo por medio físicos
	                        -- 132	Sólo por medios electrónicos.
	                        -- 133	Ambos medios
	                    _evaluar_notificacion37 = true;
	                    if (_res.id_pregunta = 37) and (_res.id_alternativa in (132,133)) then
	                        _notificacion37 = true;
	                    end if;
	                else
	                	--raise notice 'No tiene etapa 128';
	                	_notificacion37 = true;
	                end if;
	            
	                --129	Etapa de instrucción (Se evalua etapa de instrucción)
	                if _etapas ilike '%129%' then
	                    --raise notice 'Entro en etapa de instrucción: %', _etapas;
	                    -- 73	Medio utilizado para notificar en la etapa de instrucción
	                        -- 201  Sólo por medio físicos
	                        -- 203	Solo por medios eléctronicos
	                        -- 205	Ambos medios
	                    _evaluar_notificacion73 = true;
	                    if (_res.id_pregunta = 73) and (_res.id_alternativa in (203,205)) then
	                        _notificacion73 = true;
	                    end if;
	                else
	                	 --raise notice 'No tiene etapa 129';
		                _notificacion73 = true;
	                end if;
	            
	                --130	Etapa de finalización (Se evalua etapa de finalización)
	                if _etapas ilike '%130%' then
	                    --raise notice 'Entro en etapa de finalización: %', _etapas;
	                    -- 74	Medio utilizado para notificar en la etapa de finalización
	                        -- 202	Solo por medios físicos 
	                        -- 204	Solo por medios eléctronicos
	                        -- 206	Ambos medios
	                    _evaluar_notificacion74 = true;
	                    if (_res.id_pregunta = 74) and (_res.id_alternativa in (204,206)) then
	                        _notificacion74 = true;
	                    end if;
	                else
	                	--raise notice 'No tiene etapa 130';
	                	_notificacion74 = true;
	                end if;
	               
	                if (_notificacion37 = true) and (_notificacion73 = true) and (_notificacion74 = true) then
						_count_t = (_count_t + 1);
					else 
						_count_f = (_count_f + 1);
	                end if;
	               
	            end if;	

	        fetch cursor2 into _res;
	        end loop;
	        close cursor2;

        fetch cursor1 into _pro;
        end loop;
        close cursor1;

		--raise notice '_count_t: %', _count_t;
		--raise notice '_count_f: %', _count_f;
        
		if _tipo_notificacion = 0 then
			return _count_f;
		else
			return _count_t;
		end if;

    exception
        when others then
        _inssql = 'Error grave f_pa_envia_notificaciones: ' || SQLERRM || ';';
        raise notice '%', _inssql::text;
        return 0;
    end;
    $function$
"""

F_PAGOS_RES = r"""
CREATE OR REPLACE FUNCTION public.f_pagos_res(text[])
 RETURNS SETOF cpat.t_pagos
 LANGUAGE plpgsql
AS $function$
declare
    varReturn cpat.t_pagos;
    _procedimiento RECORD;
    _validado_autoridad boolean;
    _datos alias for $1;
    _inssql varchar := '';
    cursor1 refcursor;

    -- Parametros
    --   1 = Nivel central/Municipios (0/1)
    --   2 = id_institucion
	--   3 = id_procedimiento
    /* Ejemplo de como invocar la función */
	--ejecucion general
    -- select * from cpat.f_pagos(array['','','']);
    --ejecucion nivel central
    -- select * from cpat.f_pagos(array['0','','']);
    -- ejecucion municipal
    -- select * from cpat.f_pagos(array['1','','']);
    -- ejecucion por institucion
    -- select * from cpat.f_pagos(array['','129','']);
    -- ejecucion por procedimiento
    -- select * from cpat.f_pagos(array['','','626']);

    /* 
	CREATE TYPE cpat.t_pagos AS (
		codigo_procedimiento varchar(30),
		nombre_proceso_administrativo text,
		pago_asociado text,
		tipo_moneda text,
		monto text,
		estado_procedimiento text,
		id_procedimiento int4,
		codigo_rnt varchar(30),
		codigo_institucion varchar(30),
		nombre_institucion text,
		region varchar(100),
		validado_autoridad varchar(10),
		tipo_registro text,
		grupo_ltd varchar(50),
		clasificacion_bid varchar(10),
		afecta_ltd varchar(10),
		seguimiento_ltd text
	);
	*/
    
begin
    SET datestyle='ISO, DMY';
    
    _inssql = 'select 
	    ic.id as institucion_id,
	    ic.codigo, 
	    ic.descripcion as institucion,
	    ic.grupo_ltd,
		ic.afecta_ley_21180, 
		ic.seguimiento_ltd, 
		ic.clasificacion_bid,
	    pa.codigo_procedimiento,
	    pa.tipo_procedimiento,
	    pa.nombre_proceso_administrativo, 
	    pa.estado, 
	    r.id_procedimiento, 
	    r.indice, 
	    pa.codigo_rnt, 
	    ic.region,
	    (select r1.id_alternativa from cpat.respuestas r1 where r1.id_pregunta = 15 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) as pago_asociado_id,
	    (select split_part(r1.texto_libre,''||'',1) from cpat.respuestas r1 where r1.id_pregunta = 15 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) as pago_asociado_text,
	    (select split_part(r2.texto_libre,''||'',1) from cpat.respuestas r2 where r2.id_pregunta = 16 and r.id_procedimiento = r2.id_procedimiento and r.indice = r2.indice order by fecha_creacion desc limit 1) as tipo_moneda_text,
	    (select split_part(r3.texto_libre,''||'',1) from cpat.respuestas r3 where r3.id_pregunta = 17 and r.id_procedimiento = r3.id_procedimiento and r.indice = r3.indice order by fecha_creacion desc limit 1) as monto_text
	    from cpat.respuestas r 
	left join cpat.procedimiento_administrativo pa on r.id_procedimiento = pa.id
	left join cpat.instituciones ic on pa.id_institucion = ic.id 
	where pa.activo = true';
   
	if((length(_datos[3]) > 0) and (_datos[3]::integer > 0)) then
        _inssql = _inssql || ' and pa.id = ' || _datos[3]::integer;
    elsif(length(_datos[2]) > 0) then
        _inssql = _inssql || ' and ic.id = ' || _datos[2]::integer;
	elsif(length(_datos[1]) > 0) then             
        if(_datos[1]::integer = 0) then
            _inssql = _inssql || ' and LOWER(ic.tipo) not in (''mun'',''municipalidad'')';
        else
            _inssql = _inssql || ' and LOWER(ic.tipo) in (''mun'',''municipalidad'')';
        end if; 
    end if;

    _inssql = _inssql || ' and r.id_pregunta in (15,16,17) and 
        (select r1.id_alternativa from cpat.respuestas r1 where r1.id_pregunta = 15 and r.id_procedimiento = r1.id_procedimiento order by fecha_creacion desc limit 1) in (166,61)
        group by
			ic.id,
            ic.codigo, 
            ic.descripcion,
            ic.grupo_ltd,
			ic.afecta_ley_21180, 
			ic.seguimiento_ltd, 
			ic.clasificacion_bid,
            pa.codigo_procedimiento,
            pa.tipo_procedimiento,
            pa.nombre_proceso_administrativo, 
            pa.estado, 
            r.id_procedimiento, 
            r.indice, 
            pa.codigo_rnt, 
            ic.region 
        order by 
            r.id_procedimiento';
    
    open cursor1 for execute _inssql;
    fetch cursor1 into _procedimiento;
    while found loop
        
        varReturn := null;    
        if(_procedimiento.pago_asociado_id in (166,61)) then
                        
            varReturn.codigo_procedimiento := _procedimiento.codigo_procedimiento;
            varReturn.nombre_proceso_administrativo := _procedimiento.nombre_proceso_administrativo;
			varReturn.pago_asociado := _procedimiento.pago_asociado_text;
			varReturn.tipo_moneda := _procedimiento.tipo_moneda_text;
			varReturn.monto := _procedimiento.monto_text;
            varReturn.estado_procedimiento := _procedimiento.estado;
            varReturn.id_procedimiento := _procedimiento.id_procedimiento;
            varReturn.codigo_rnt := _procedimiento.codigo_rnt;
            varReturn.codigo_institucion := _procedimiento.codigo;
            varReturn.nombre_institucion := _procedimiento.institucion;
            varReturn.region := _procedimiento.region;
			varReturn.grupo_ltd := _procedimiento.grupo_ltd;

			case 
                when _procedimiento.clasificacion_bid is true then varReturn.clasificacion_bid := 'Sí';
                else varReturn.clasificacion_bid := null;
            end case;

            case 
                when _procedimiento.afecta_ley_21180 = '0' then varReturn.afecta_ltd := 'No';
                when _procedimiento.afecta_ley_21180 = '1' then varReturn.afecta_ltd := 'Sí';
                else varReturn.afecta_ltd := null;
            end case;
        
            case 
                when _procedimiento.seguimiento_ltd = '0' then varReturn.seguimiento_ltd := 'No';
                when _procedimiento.seguimiento_ltd = '1' then varReturn.seguimiento_ltd := 'Sí';
                when _procedimiento.seguimiento_ltd = '2' then varReturn.seguimiento_ltd := 'Sí, Seguimiento Corfo';
                when _procedimiento.seguimiento_ltd = '3' then varReturn.seguimiento_ltd := 'Sí, Seguimiento Hospitales';
				when _procedimiento.seguimiento_ltd = '4' then varReturn.seguimiento_ltd := 'Sí, Voluntario';
                else varReturn.seguimiento_ltd := null;
            end case;

            /* tipo de registro */
            case
                WHEN _procedimiento.tipo_procedimiento = 'PA' THEN varReturn.tipo_registro := 'Procedimiento administrativo de función común';
                WHEN _procedimiento.tipo_procedimiento = 'PT' THEN varReturn.tipo_registro := 'Procedimiento administrativo de función específica';
                WHEN _procedimiento.tipo_procedimiento = 'TR' THEN varReturn.tipo_registro := 'Otra Tramitación';
                else null;
            end case;

            /* validación de autoridad */
            select * from cpat.f_detecta_cierre(_procedimiento.institucion_id,3) into _validado_autoridad;
            case 
                when _validado_autoridad is true then varReturn.validado_autoridad := 'Sí';
                else varReturn.validado_autoridad := null;
            end case;    

            return next varReturn;
                
        end if;
    
    fetch cursor1 into _procedimiento;
    end loop;
    close cursor1;

exception
    when others then
    _inssql = 'Error grave f_pagos: ' || SQLERRM || ';';
    raise notice '%', _inssql::text;
    
    return next varReturn;
end;
$function$
"""

F_TRANSACCIONES_RES = r"""
CREATE OR REPLACE FUNCTION public.f_transacciones_res(_tipo_institucion integer, _id_institucion integer, _anio integer)
 RETURNS SETOF cpat.t_transacciones
 LANGUAGE plpgsql
AS $function$
declare
    _sin_info varchar := 'Sin información';
    varReturn cpat.t_transacciones;
    _inssql varchar := '';
    _passql varchar := '';
    _regsql varchar := '';
    _rec RECORD;

    _validado_ctd boolean;
    _validado_autoridad boolean;
    _ultimo_inst_id integer := -1;

    cursor3 refcursor;
    _ressql varchar := '';
    _respuestas RECORD;
    _total integer;


    _tiene_error_sin_info boolean;
    _tiene_registros boolean;

    -- Parametros
        --   1 = Nivel central/Municipios (0/1)
        --   2 = id_institucion
        --   3 = año a consultar
    /* Ejemplo de como invocar la función */
    -- ejecucion por institucion
        --ejecucion nivel central
        -- select * from cpat.f_transacciones(0,0,2024);
        -- ejecucion municipal
        -- select * from cpat.f_transacciones(1,0,2024);
        -- ejecucion por institucion
        -- select * from cpat.f_transacciones(1,50,2024);
    /*
	CREATE TYPE cpat.t_transacciones AS (
		codigo_institucion varchar(30),
		nombre_institucion text,
		estado_registro text,
		validado_autoridad varchar(10),
		validado_ctd varchar(10),
		tipo_institucion varchar(50),
		detalle_tipo_institucion varchar(50),
		grupo_ltd varchar(50),
		sigla varchar(20),
		region varchar(200),
		tipologia_subdere varchar(50),
		id_registro int4,
		codigo_registro varchar(30),
		nombre_registro text,
		vigencia_canal varchar(50),
		canal_transaccional varchar(50),
		enero varchar(50),
		febrero varchar(50),
		marzo varchar(50),
		abril varchar(50),
		mayo varchar(50),
		junio varchar(50),
		julio varchar(50),
		agosto varchar(50),
		septiembre varchar(50),
		octubre varchar(50),
		noviembre varchar(50),
		diciembre varchar(50),
		total varchar(50),
		estado_transaccion_id int4,
		estado_transaccion text,
		clasificacion_bid varchar(10),
		afecta_ltd varchar(10),
		seguimiento_ltd text
	);
    */
begin
    SET datestyle='ISO, DMY';

    -- 1. Construcción de query dinámica para Instituciones
    --_inssql = 'select ii.id, ii.codigo, ii.descripcion, ii.tipo, ii.sigla, ii.grupo_ltd, ii.region, ii.tipologia_subdere from cpat.instituciones ii where';

    -- 1. Construcción de query de Instituciones incluyendo los cierres de forma nativa
    -- Al poner las funciones aquí, Postgres las ejecuta UNA SOLA VEZ por institución elegida.
    _inssql = 'select ii.id, ii.codigo, ii.descripcion, ii.tipo, ii.sigla, ii.grupo_ltd, ii.region, ii.tipologia_subdere,
			  ii.afecta_ley_21180, ii.seguimiento_ltd, ii.clasificacion_bid, ' ||
              'cpat.f_detecta_cierre(ii.id, 2) as cierre_ctd, ' ||
              'cpat.f_detecta_cierre(ii.id, 3) as cierre_autoridad ' ||
              'from cpat.instituciones ii where';

    if (_id_institucion > 0) then
        _inssql = _inssql || ' ii.id = ' || _id_institucion;
    else
        if(_tipo_institucion = 0) then -- Corregido parámetro de entrada
            _inssql = _inssql || ' LOWER(ii.tipo) not in (''mun'',''' || 'municipalidad' || ''')';
        else
            _inssql = _inssql || ' LOWER(ii.tipo) in (''mun'',''' || 'municipalidad' || ''')';
        end if;
    end if;

    -- 2. Construcción de query dinámica para Procedimientos
    IF (_id_institucion > 0) THEN
        -- CASO 1: Consulta por Institución específica
        _passql := $$
            select
                pa.id as id_registro, pa.codigo_procedimiento, pa.id_institucion as id_institucion,
                pa.nombre_proceso_administrativo, pa.estado as estado_registro,
                c.id as canal_id, c.canal, 'Vigente'::varchar as vigencia_canal
            from cpat.procedimiento_administrativo pa
            join cpat.respuestas r on pa.id = r.id_procedimiento and r.id_pregunta = 27
            join cpat.canales c on r.id_alternativa = c.id_respuesta
            where pa.estado in ('Pendiente','Completado')
                and pa.activo = true
                and pa.codigo_procedimiento is not null
                and pa.id_institucion = $$ || _id_institucion || $$
        $$;
    ELSE
        -- CASO 2: Reporte General Histórico para Administrador
        _passql := $$
            select
                t.codigo_procedimiento, t.oae as id_institucion, t.anio, t.canal as canal_id, c.canal, c.id_respuesta, c.id_pregunta,
                pa.id as id_registro, pa.nombre_proceso_administrativo, pa.estado as estado_registro,
                CASE
                    WHEN EXISTS (
                        SELECT 1 FROM cpat.respuestas r
                        WHERE r.id_procedimiento = pa.id
                        AND r.id_alternativa = c.id_respuesta
                        AND r.id_pregunta = c.id_pregunta::int
                    ) THEN 'Vigente'::varchar ELSE 'No vigente'::varchar
                END AS vigencia_canal
            from cpat.transacciones t
            join cpat.procedimiento_administrativo pa on t.id_procedimiento = pa.id
            join cpat.canales c on t.canal = c.id
            where
                pa.estado in ('Pendiente','Completado')
                and pa.activo = true
                and pa.codigo_procedimiento is not null
                and t.anio = $$ || _anio || $$ -- Corregido filtro de año externo
            group by
                t.codigo_procedimiento, t.oae, t.anio, t.canal, c.canal, c.id_respuesta, c.id_pregunta,
                pa.id, pa.nombre_proceso_administrativo, pa.estado
        $$;
    END IF;

    -- 3. Query Principal Unificada con CTEs
    _regsql := $$
        WITH p_instituciones AS (
            $$ || _inssql || $$
        ),
        p_procedimientos AS (
            $$ || _passql || $$
        )
        SELECT
            i.id as id_institucion, i.codigo as codigo_institucion, i.descripcion as nombre_institucion, i.tipo, i.sigla,
			i.grupo_ltd, i.region, i.tipologia_subdere, i.afecta_ley_21180, i.seguimiento_ltd, i.clasificacion_bid,
            i.cierre_ctd, i.cierre_autoridad, p.id_registro, p.codigo_procedimiento, p.nombre_proceso_administrativo,
			p.estado_registro, p.canal_id, p.canal, p.vigencia_canal
        FROM p_instituciones i
        JOIN p_procedimientos p ON i.id = p.id_institucion
        ORDER BY i.descripcion ASC, p.nombre_proceso_administrativo ASC
    $$;

    -- 4. Bucle e inyección del parámetro USING
    FOR _rec IN EXECUTE _regsql USING _sin_info LOOP

        -- Asignación estructurada de metadatos de institución y proceso
        varReturn.codigo_institucion    := _rec.codigo_institucion;
        varReturn.nombre_institucion    := _rec.nombre_institucion;
        varReturn.detalle_tipo_institucion := _rec.tipo;
        varReturn.grupo_ltd             := _rec.grupo_ltd;
        varReturn.region                := _rec.region;
        varReturn.sigla                 := _rec.sigla;
        varReturn.tipologia_subdere     := _rec.tipologia_subdere;
        varReturn.id_registro           := _rec.id_registro;
        varReturn.codigo_registro       := _rec.codigo_procedimiento;
        varReturn.nombre_registro       := _rec.nombre_proceso_administrativo;
        varReturn.estado_registro       := _rec.estado_registro;
        varReturn.canal_transaccional   := _rec.canal;
        varReturn.vigencia_canal        := _rec.vigencia_canal;
        varReturn.validado_ctd       := CASE WHEN _rec.cierre_ctd THEN 'Sí' ELSE NULL END;
        varReturn.validado_autoridad := CASE WHEN _rec.cierre_autoridad THEN 'Sí' ELSE NULL END;
		varReturn.clasificacion_bid := CASE WHEN _rec.clasificacion_bid THEN 'Sí' ELSE NULL END;

		varReturn.afecta_ltd := CASE _rec.afecta_ley_21180
								    WHEN '1' THEN 'Sí'
								    WHEN '0' THEN 'No'
								    ELSE NULL
								END;

		varReturn.seguimiento_ltd := CASE _rec.seguimiento_ltd
									    WHEN '0' THEN 'No'
									    WHEN '1' THEN 'Sí'
									    WHEN '2' THEN 'Sí, Seguimiento Corfo'
									    WHEN '3' THEN 'Sí, Seguimiento Hospitales'
									    WHEN '4' THEN 'Sí, Voluntario'
									    ELSE NULL
									END;

        -- Estado de transacciones histórico
        SELECT * FROM cpat.f_estado_transacciones(_rec.id_registro, _anio) INTO varReturn.estado_transaccion_id;
        varReturn.estado_transaccion := CASE varReturn.estado_transaccion_id
            WHEN 1 THEN 'No informa transacciones'
            WHEN 2 THEN 'Declara no tener información'
            WHEN 3 THEN 'Sin demanda'
            WHEN 4 THEN 'Informa transacciones'
            ELSE NULL
        END;

        -- CRÍTICO: LIMPIEZA DE VARIABLES MENSUALES (Evita arrastre de basura)
        varReturn.enero := NULL; varReturn.febrero := NULL; varReturn.marzo := NULL;
        varReturn.abril := NULL; varReturn.mayo := NULL; varReturn.junio := NULL;
        varReturn.julio := NULL; varReturn.agosto := NULL; varReturn.septiembre := NULL;
        varReturn.octubre := NULL; varReturn.noviembre := NULL; varReturn.diciembre := NULL;
        varReturn.total := NULL;

        -- Inicializamos los acumuladores por procedimiento
        -- _total := 0;
        _total := -1;
        _tiene_error_sin_info := false;
        _tiene_registros := false;

        FOR _respuestas IN
            SELECT t.mes, t.cantidad
            FROM cpat.transacciones t
            WHERE t.id_procedimiento = _rec.id_registro
              AND t.anio = _anio
              AND t.canal = _rec.canal_id
        LOOP
            _tiene_registros := true;

            -- Evaluamos la cantidad
            IF (_respuestas.cantidad < 0) THEN
                _tiene_error_sin_info := true;
            ELSE
                IF (_total = -1) THEN
                    _total := 0;
                END IF;
                _total := _total + _respuestas.cantidad;
            END IF;

            -- Mapeo directo al campo correspondiente
            CASE _respuestas.mes
                WHEN 1  THEN varReturn.enero      := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 2  THEN varReturn.febrero    := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 3  THEN varReturn.marzo      := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 4  THEN varReturn.abril      := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 5  THEN varReturn.mayo       := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 6  THEN varReturn.junio      := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 7  THEN varReturn.julio      := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 8  THEN varReturn.agosto     := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 9  THEN varReturn.septiembre := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 10 THEN varReturn.octubre    := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 11 THEN varReturn.noviembre  := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                WHEN 12 THEN varReturn.diciembre  := CASE WHEN _respuestas.cantidad >= 0 THEN _respuestas.cantidad::varchar ELSE _sin_info END;
                ELSE NULL;
            END CASE;

            IF (_total = -1) THEN
                varReturn.total := _sin_info;
            ELSE
                varReturn.total := _total;
            END IF;

        END LOOP;

        RETURN NEXT varReturn;
    END LOOP;

EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'Error grave f_transacciones: %', SQLERRM;
    RETURN NEXT varReturn;
END;
$function$
"""

# (firma, definición) de cada función, en orden alfabético
FUNCIONES = [
    ("public.f_chequeo_digital_res(integer)", F_CHEQUEO_DIGITAL_RES),
    ("public.f_detecta_cierre_res(integer, integer)", F_DETECTA_CIERRE_RES),
    ("public.f_documentos_requeridos_res(text[])", F_DOCUMENTOS_REQUERIDOS_RES),
    ("public.f_estadisticas_nomina_res(text[])", F_ESTADISTICAS_NOMINA_RES),
    ("public.f_estado_avance_res(text[])", F_ESTADO_AVANCE_RES),
    ("public.f_estado_institucion_res(integer, integer)", F_ESTADO_INSTITUCION_RES),
    ("public.f_estado_interop_res(integer)", F_ESTADO_INTEROP_RES),
    ("public.f_estado_notificaciones_res(integer)", F_ESTADO_NOTIFICACIONES_RES),
    ("public.f_estado_transacciones_res(integer, integer)", F_ESTADO_TRANSACCIONES_RES),
    ("public.f_marco_normativo_res(text[])", F_MARCO_NORMATIVO_RES),
    ("public.f_nomina_pa_res(text[])", F_NOMINA_PA_RES),
    ("public.f_pa_envia_notificaciones_res(integer, integer, character varying)", F_PA_ENVIA_NOTIFICACIONES_RES),
    ("public.f_pagos_res(text[])", F_PAGOS_RES),
    ("public.f_transacciones_res(integer, integer, integer)", F_TRANSACCIONES_RES),
]


def upgrade():
    for firma, _ in FUNCIONES:
        op.execute(f"DROP FUNCTION IF EXISTS {firma}")


def downgrade():
    # Los downgrades de las migraciones que las crearon esperan que existan
    for _, definicion in FUNCIONES:
        op.execute(definicion)
