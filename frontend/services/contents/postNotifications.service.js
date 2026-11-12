import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Solicitud de datos de notificaciones
 *
 *
 */
export const postNotificationsService = (body) => {
    const controller = loadAbort()
    let url = API_BASE + '/contenidos/notificaciones_automaticas'

    const config = { headers: sessionAuthHeaders({ json: true }) }
    return {
        call: axios.post(url, body, config),
        controller,
    }
}
