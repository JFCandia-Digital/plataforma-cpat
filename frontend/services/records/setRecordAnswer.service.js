import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'
import { useRecordStore } from '~/stores/record.store'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 *
 * Guardar data de formulario
 * @returns estado de guardado de registro
 *
 */
export const setRecordAnswerService = (ca_id, answers, percent, oae_id, rut) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const recordStore = useRecordStore()

    const url = env.public.API_CARAC + '/caracterizacion/formulario/respuesta/'
    const config = {
        headers: sessionAuthHeaders({ json: true, rut, oae: oae_id }),
    }

    const data = answers.map((obj) => {
        return { ...obj, is_complete: percent == '100.0' }
    })
   
    const newData = data.map((obj) => { 
       
      /*  if (!obj.hasOwnProperty('fecha_creacion')) {
          
           if(obj.id_pregunta === 2 && data.length === 1){
         
            obj.fecha_creacion = customMoment(recordStore.info.created_at).utcOffset('-0300').format('YYYY-MM-DD HH:mm:ss')
           }else {
            obj.fecha_creacion = customMoment(recordStore.info.created_at).format('YYYY-MM-DD HH:mm:ss')
           }
           
        }*/

        if (obj.indice != 1) {
            const largo = (obj.indice + '').length
            return {
                ...obj,
                metadata: {
                    texto_libre: obj?.metadata?.texto_libre + '||' + obj?.metadata?.id_alternativas_escogidas,
                    id_alternativas_escogidas: getMetadata(obj?.metadata),
                },
                id_pregunta: parseInt((obj.id_pregunta + '').slice(0, -largo)),
            }
        } else {
            const newObj = { ...obj }
          
            delete newObj.metadata.outer
            if ( newObj.id_pregunta === 2){
               
                //delete newObj.fecha_creacion
            }
            /* Caso borde cuando se crea por primera vez un registro y no se cuenta con las respuestas, para obtener el id de las alternativas  */
            if (answers.length === 1 && answers[0].id_pregunta === 2) {
               //delete newObj.fecha_creacion
                /*const initial_answer = getRecordSchemaService(ca_id, sessionStore.profile.oae_id, sessionStore.user.rut)*/
                const create_metadata = { id_alternativas_escogidas: [262], texto_libre: answers[0].metadata.texto_libre }

                return {
                    ...newObj,
                    metadata: create_metadata,
                }
            } else {
                let onlyShow = newObj            
                onlyShow.metadata.id_alternativas_escogidas=alternativeIsVisible(onlyShow.metadata.id_alternativas_escogidas)
                return onlyShow
            }
        }
    })

    const clearEmptyData = newData.filter(
        (obj) =>
            (obj.metadata?.texto_libre != null && obj.metadata?.texto_libre != '') ||
            obj.metadata?.id_alternativas_escogidas?.length
    )

    return {
        call: axios.put(url + ca_id, clearEmptyData, config),
        controller,
    }
}

const getMetadata = (metadata) => {
    if (metadata?.outer) {
        const _outer = filterNumericValues(metadata.outer)
        return _outer
    }
    if (metadata?.id_alternativas_escogidas) {
        const alternativa_escogida = filterNumericValues(metadata.id_alternativas_escogidas)
        return alternativa_escogida
    }

    return []
}

const filterNumericValues = (array) => array.filter((value) => typeof value === 'number' && !isNaN(value))

const alternativeIsVisible = (id_alternativa_selected) => {
  
    const recordStore = useRecordStore()
    //Buscamos el objeto alternativa escogido
   
    let items = id_alternativa_selected.map(alt=>(recordStore.alternatives.find((item) => item.id_alternativa == alt)));
    //Validamos hasta ultimo momento que este visible

    // console.log(items);

    for (let xx of items) {

        // console.log(items[xx]);

    }


    items=items.filter(item=>item?.show!==false).map(element=>element.id_alternativa)
    return items
}
