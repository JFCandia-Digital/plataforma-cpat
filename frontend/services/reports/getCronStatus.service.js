import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Solicitud de datos de notificaciones
 *
 */
export const getCronStatusService = (id) => {
    const controller = loadAbort()
    const path = '/reports/jobs/'

    let url = API_BASE + path

    const config = { headers: sessionAuthHeaders() }
    return {
        call: axios.get(url + id, config),
        controller,
    }
}
