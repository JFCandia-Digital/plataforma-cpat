import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Solicitud de datos de notificaciones
 *
 *
 */
export const getNotificationsByIdService = (id) => {
    const controller = loadAbort()

    let url = API_BASE + '/contenidos/notificaciones_automaticas/?id=' + id

    const config = { headers: sessionAuthHeaders() }
    return {
        call: axios.get(url, config),
        controller,
    }
}
