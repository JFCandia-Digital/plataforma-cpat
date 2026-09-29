"""0135 modificacion_vistas_indicadores

Revision ID: 31fe37839262
Revises: 37f903ca508a
Create Date: 2023-12-19 13:30:39.330613

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '31fe37839262'
down_revision = '37f903ca508a'
branch_labels = None
depends_on = None


def upgrade() -> None:
    
    op.execute(
        """
        create or replace view cpat.indicador_proc_adm_digitales  as
            --Nivel 5
                select pa.id_institucion , pa.id  
                from cpat.respuestas r 
                inner join cpat.procedimiento_administrativo pa 
                on pa.id = r.id_procedimiento 
                where r.id_alternativa = 88 -- Solicita documentos no, pasa directo
                    and	pa.estado in ('Pendiente','Completado') 
                intersect
                select pa.id_institucion , pa.id
                from cpat.respuestas r 
                inner join cpat.procedimiento_administrativo pa 
                on pa.id = r.id_procedimiento 
                where r.id_alternativa = 181   -- alternarivas todas las etapas.
                    and	pa.estado in ('Pendiente','Completado') 
                intersect
                -- Identidad digital  Ok
                select pa.id_institucion , pa.id
                from cpat.respuestas r 
                inner join cpat.procedimiento_administrativo pa 
                on pa.id = r.id_procedimiento 
                where r.id_alternativa in (117,118)  -- opcines no utiliza y clave única
                    and	pa.estado in ('Pendiente','Completado') 
                --soporte electronico: Alcance de las plataformas electrónicas nro 24 (todas las etapas)  Ok
                
                intersect
                    -- Datos y documentos: Solicita datos documentos y o epedientes electronicos (Pregunta 31)  ok
                select pa.id_institucion , pa.id
                from cpat.respuestas r 
                inner join cpat.procedimiento_administrativo pa 
                on pa.id = r.id_procedimiento 
                where r.id_alternativa = 142 -- Solicita documentos no, pasa directo
                    and	pa.estado in ('Pendiente','Completado') 

                union
                select pa.id_institucion , pa.id
                from cpat.respuestas r 
                inner join cpat.procedimiento_administrativo pa 
                on pa.id = r.id_procedimiento 
                where ( r.id_alternativa = 140  ) --Si es si, debe se
                    and	pa.estado in ('Pendiente','Completado') 

                intersect 
                select pa.id_institucion , pa.id
                from cpat.respuestas r 
                inner join cpat.procedimiento_administrativo pa 
                on pa.id = r.id_procedimiento 
                where r.id_alternativa = 145 -- Interopero electronicamente
                    and	pa.estado in ('Pendiente','Completado') 

                intersect 
                select pa.id_institucion , pa.id
                from cpat.respuestas r 
                inner join cpat.procedimiento_administrativo pa 
                on pa.id = r.id_procedimiento 
                where r.id_alternativa = 213 -- y usa pisse
                    and	pa.estado in ('Pendiente','Completado') 

                --##########################
                --
                intersect
                select pa.id_institucion, pa.id
                from cpat.respuestas r 
                inner join cpat.procedimiento_administrativo pa
                on pa.id = r.id_procedimiento 
                where r.id_alternativa in ( 246, 248 )  -- Realiza envios pat.digital Doc digital (DGD) o Realiza por medios propios y DOC DigiTAL
                    and	pa.estado in ('Pendiente','Completado') 
                    and pa.tipo_procedimiento  in ('PT', 'PA')
                -- indique si realiza notificaciones
                intersect 
                -- Utiliza notificaciones
                select pa.id_institucion , pa.id
                from cpat.respuestas r 
                inner join cpat.procedimiento_administrativo pa 
                on pa.id = r.id_procedimiento 
                where r.id_alternativa = 127 -- Es no, pasa. directo  or
                    and	pa.estado in ('Pendiente','Completado') 
                    and pa.tipo_procedimiento  in ('PT', 'PA')
                union
                --## Opcion 1
                select pa.id_institucion , pa.id
                from cpat.respuestas r 
                inner join cpat.procedimiento_administrativo pa 
                on pa.id = r.id_procedimiento 
                where r.id_alternativa = 126 --Si es si, entonces evaluar inicio, instruccion, finalización
                    and	pa.estado in ('Pendiente','Completado') 
                    and pa.tipo_procedimiento  in ('PT', 'PA')
                intersect
                select a.id_institucion, a.id_procedimiento from(	
                
                    select 
                        pa.id_institucion,
                        r.id_procedimiento,
                        -- Nunca puede ser 1, si es uno entonces no seleccionó la opción correcta. Si es cero, no se seleccionó
                        case 
                            when count(*) in (0,2) then true
                            when count(*) = 1 then false
                        end as res
                        
                    from cpat.respuestas r 
                    inner join cpat.procedimiento_administrativo pa 
                    on pa.id = r.id_procedimiento 
                    where  r.id_alternativa  in (  132, 133 ) 
                        and	pa.estado in ('Pendiente','Completado') 
                        and pa.tipo_procedimiento  in ('PT', 'PA')
                    group by r.id_procedimiento, pa.id_institucion
                    union
                    select 
                        pa.id_institucion,
                        r.id_procedimiento,
                        case 
                            when count(*) in (0,2) then true
                            when count(*) = 1 then false
                        end as res
                        
                    from cpat.respuestas r 
                    inner join cpat.procedimiento_administrativo pa 
                    on pa.id = r.id_procedimiento 
                    where r.id_alternativa  in ( 203, 205 ) 
                        and	pa.estado in ('Pendiente','Completado') 
                        and pa.tipo_procedimiento  in ('PT', 'PA')
                    group by r.id_procedimiento, pa.id_institucion
                    union
                    select  
                        pa.id_institucion,
                        r.id_procedimiento,
                        case 
                            when count(*) in (0,2) then true
                            when count(*) = 1 then false
                        end as res
                        
                    from cpat.respuestas r  
                    inner join cpat.procedimiento_administrativo pa 
                    on pa.id = r.id_procedimiento 
                    where r.id_alternativa  in ( 202, 204 ) 
                        and	pa.estado in ('Pendiente','Completado') 
                        and pa.tipo_procedimiento  in ('PT', 'PA')
                    group by r.id_procedimiento, pa.id_institucion
                    
                ) a 
                group by a.id_procedimiento, a.id_institucion
                having bool_and(a.res)

        """
    )
    
    op.execute(
        """
        create or replace view cpat.proc_tramites_digitales as
                select pa.id_institucion , pa.id
                from cpat.respuestas r 
                inner join cpat.procedimiento_administrativo pa 
                on pa.id = r.id_procedimiento 
                where r.id_alternativa = 88 
                    and	pa.estado in ('Pendiente','Completado') 
                    and pa.tipo_procedimiento = 'PT'
                intersect 
                -- Identidad digital  Ok
                select pa.id_institucion , pa.id
                from cpat.respuestas r 
                inner join cpat.procedimiento_administrativo pa 
                on pa.id = r.id_procedimiento 
                where r.id_alternativa in (117, 118)  --no utiliza mecanismos de autenticación, Clave única
                    and	pa.estado in ('Pendiente','Completado') 
                    and pa.tipo_procedimiento = 'PT'
                intersect 
                --############## 
                -- Datos y documentos: Solicita datos documentos y o epedientes electronicos (Pregunta 31)  ok
                select pa.id_institucion , pa.id
                from cpat.respuestas r 
                inner join cpat.procedimiento_administrativo pa 
                on pa.id = r.id_procedimiento 
                where r.id_alternativa = 142 -- Solicita documentos no, pasa directo
                    and	pa.estado in ('Pendiente','Completado') 
                    and pa.tipo_procedimiento = 'PT'
                union
                select pa.id_institucion , pa.id
                from cpat.respuestas r 
                inner join cpat.procedimiento_administrativo pa 
                on pa.id = r.id_procedimiento 
                where ( r.id_alternativa = 140  ) --Si es si, debe se
                    and	pa.estado in ('Pendiente','Completado') 
                    and pa.tipo_procedimiento = 'PT'
                intersect 
                select pa.id_institucion , pa.id
                from cpat.respuestas r 
                inner join cpat.procedimiento_administrativo pa 
                on pa.id = r.id_procedimiento 
                where r.id_alternativa = 145 -- Interopero electronicamente
                    and	pa.estado in ('Pendiente','Completado') 
                    and pa.tipo_procedimiento = 'PT'
                intersect 
                select pa.id_institucion , pa.id
                from cpat.respuestas r 
                inner join cpat.procedimiento_administrativo pa 
                on pa.id = r.id_procedimiento 
                where r.id_alternativa = 213 -- y usa pisse
                    and	pa.estado in ('Pendiente','Completado') 
                    and pa.tipo_procedimiento = 'PT'
                --##########################
                
                intersect 
                -- Soporte electronico: Indique segun corresponda si este registro cuenta con expediente (pregunta 19)  Ok
                select pa.id_institucion , pa.id
                from cpat.respuestas r 
                inner join cpat.procedimiento_administrativo pa 
                on pa.id = r.id_procedimiento 
                where r.id_alternativa in (103, 104 ) -- deben ser expediente electronico o ambos respectivmente
                    and	pa.estado in ('Pendiente','Completado') 
                    and pa.tipo_procedimiento = 'PT'
                intersect 
                --soporte electronico: Alcance de las plataformas electrónicas nro 24 (todas las etapas)  Ok
                select pa.id_institucion , pa.id
                from cpat.respuestas r 
                inner join cpat.procedimiento_administrativo pa 
                on pa.id = r.id_procedimiento 
                where r.id_alternativa = 181   -- alternarivas todas las etapas.
                    and	pa.estado in ('Pendiente','Completado') 
                    and pa.tipo_procedimiento = 'PT'
                intersect
                -- Datos y documentos: Envìo de comunicaciones oficiales nro 33.
                select pa.id_institucion, pa.id
                from cpat.respuestas r 
                inner join cpat.procedimiento_administrativo pa
                on pa.id = r.id_procedimiento 
                where r.id_alternativa in ( 246, 248 )  -- Realiza envios pat.digital Doc digital (DGD) o Realiza por medios propios y DOC DigiTAL
                    and	pa.estado in ('Pendiente','Completado') 
                    and pa.tipo_procedimiento = 'PT'
                
                
                -- ### Union compleja
                -- indique si realiza notificaciones
                intersect 
                
                select pa.id_institucion , pa.id
                from cpat.respuestas r 
                inner join cpat.procedimiento_administrativo pa 
                on pa.id = r.id_procedimiento 
                where r.id_alternativa = 127 -- Es no, pasa. directo  or
                    and	pa.estado in ('Pendiente','Completado') 
                    and pa.tipo_procedimiento = 'PT'
                union
                --## Opcion 1
                select pa.id_institucion , pa.id
                from cpat.respuestas r 
                inner join cpat.procedimiento_administrativo pa 
                on pa.id = r.id_procedimiento 
                where r.id_alternativa = 126 --Si es si, entonces evaluar inicio, instruccion, finalización
                    and	pa.estado in ('Pendiente','Completado') 
                    and pa.tipo_procedimiento = 'PT'
                intersect
                select a.id_institucion, a.id_procedimiento from(	
                
                    select 
                        pa.id_institucion,
                        r.id_procedimiento,
                        case 
                            when count(*) in (0,2) then true
                            when count(*) = 1 then false
                        end as res
                        
                    from cpat.respuestas r 
                    inner join cpat.procedimiento_administrativo pa 
                    on pa.id = r.id_procedimiento 
                    where  r.id_alternativa  in ( 132, 133 ) --
                        and	pa.estado in ('Pendiente','Completado') 
                        and pa.tipo_procedimiento = 'PT'
                    group by r.id_procedimiento, pa.id_institucion
                    union
                    select 
                        pa.id_institucion,
                        r.id_procedimiento,
                        case 
                            when count(*) in (0,2) then true
                            when count(*) = 1 then false
                        end as res
                        
                    from cpat.respuestas r 
                    inner join cpat.procedimiento_administrativo pa 
                    on pa.id = r.id_procedimiento 
                    where r.id_alternativa  in ( 203, 205 ) 
                        and	pa.estado in ('Pendiente','Completado') 
                        and pa.tipo_procedimiento = 'PT'
                    group by r.id_procedimiento, pa.id_institucion
                    union
                    select  
                        pa.id_institucion,
                        r.id_procedimiento,
                        case 
                            when count(*) in (0,2) then true
                            when count(*) = 1 then false
                        end as res
                        
                    from cpat.respuestas r  
                    inner join cpat.procedimiento_administrativo pa 
                    on pa.id = r.id_procedimiento 
                    where r.id_alternativa  in ( 206, 204 ) 
                        and	pa.estado in ('Pendiente','Completado') 
                        and pa.tipo_procedimiento = 'PT'
                    group by r.id_procedimiento, pa.id_institucion
                    
                ) a 
                group by a.id_procedimiento, a.id_institucion
                having bool_and(a.res)
        """
    )

def downgrade() -> None:
    op.execute('cpat.indicador_proc_adm_digitales')
    op.execute('cpat.proc_tramites_digitales')