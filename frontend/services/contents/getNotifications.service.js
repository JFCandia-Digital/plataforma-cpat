import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Solicitud de datos de notificaciones
 *
 *
 */
export const getNotificationsService = () => {
    const controller = loadAbort()

    let url = API_BASE + '/contenidos/notificaciones_automaticas/'

    const config = { headers: sessionAuthHeaders() }
    return {
        call: axios.get(url, config),
        controller,
    }
}
