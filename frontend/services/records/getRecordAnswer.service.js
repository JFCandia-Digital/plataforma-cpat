import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Leer data de formulario
 * @returns listado con respuestas de un formulario en especifico
 *
 */
export const getRecordAnswerService = (record_code, oae_id, rut) => {
    const controller = loadAbort()
    const url = API_BASE + '/caracterizacion/formulario/respuesta/'
    const config = { headers: sessionAuthHeaders({ rut }) }
    return {
        call: axios.get(url + record_code, config),
        controller,
    }
}
