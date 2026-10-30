"""0105 Correccion reportes

Revision ID: dec20a62b277
Revises: 06d755205a30
Create Date: 2023-10-23 12:50:21.939624

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "dec20a62b277"
down_revision = "06d755205a30"
branch_labels = None
depends_on = None


def upgrade() -> None:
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
                where r.id_alternativa in (118, 119) 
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
                where r.id_alternativa in (103, 200 ) -- deben ser expediente electronico o ambos respectivmente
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
                    where  r.id_alternativa  in ( 128, 132, 133 ) 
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
                    where r.id_alternativa  in ( 129, 203, 205 ) 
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
                    where r.id_alternativa  in ( 130, 202, 204 ) 
                        and	pa.estado in ('Pendiente','Completado') 
                        and pa.tipo_procedimiento = 'PT'
                    group by r.id_procedimiento, pa.id_institucion
                    
                ) a 
                group by a.id_procedimiento, a.id_institucion
                having bool_and(a.res)

        """
    )

    op.execute(
        """
            update cpat.indicadores set  
            query = 'select count(*) from cpat.proc_tramites_digitales pa where pa.id_institucion is not null'
            where id = 18
        """
    )


def downgrade() -> None:
    op.execute("drop view cpat.proc_tramites_digitales")
