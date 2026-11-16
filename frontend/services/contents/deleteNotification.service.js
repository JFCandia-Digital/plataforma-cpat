import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Solicitud de datos de notificaciones
 *
 *
 */
export const deleteNotificationService = (id) => {
    const controller = loadAbort()
    let url = API_BASE + '/contenidos/notificaciones_automaticas/' + id

    const config = { headers: sessionAuthHeaders() }
    return {
        call: axios.delete(url, config),
        controller,
    }
}
