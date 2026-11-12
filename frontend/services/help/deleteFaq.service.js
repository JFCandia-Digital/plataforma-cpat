import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Solicitud de datos de notificaciones
 *
 *
 */
export const deleteFaqService = (id) => {
    const controller = loadAbort()
    let url = API_BASE + '/ayuda/preguntas_frecuentes/' + id

    const config = { headers: sessionAuthHeaders() }
    return {
        call: axios.delete(url, config),
        controller,
    }
}
