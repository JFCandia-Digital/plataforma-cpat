import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 *
 * Solicitud de datos de notificaciones
 *
 *
 */
export const patchResourceService = (body) => {
    const controller = loadAbort()
    let url = API_BASE + '/contenidos/documentos'

    const config = { headers: sessionAuthHeaders({ json: true }) }
    return {
        call: axios.patch(url, body, config),
        controller,
    }
}
