"""0111 merge point & Actualización vistas e indices

Revision ID: 94381280846f
Revises: 37effda98015, b25bdeddc159
Create Date: 2023-10-26 18:37:32.408129

"""
from alembic import op
import sqlalchemy as sa
from data_migration.utils import upsert_from

# revision identifiers, used by Alembic.
revision = '94381280846f'
down_revision = ('37effda98015', 'b25bdeddc159')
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
                where  r.id_alternativa  in ( 128, 132, 133 ) 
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
                where r.id_alternativa  in ( 129, 203, 205 ) 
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
                where r.id_alternativa  in ( 130, 202, 204 ) 
                    and	pa.estado in ('Pendiente','Completado') 
                    and pa.tipo_procedimiento  in ('PT', 'PA')
                group by r.id_procedimiento, pa.id_institucion
                
            ) a 
            group by a.id_procedimiento, a.id_institucion
            having bool_and(a.res)
	
        """
    )

    #upsert_from('sql_scripts/data/update_20231026/indicadores.csv', 'indicadores', 'cpat', 'id')

def downgrade() -> None:
    op.execute('cpat.indicador_proc_adm_digitales')
