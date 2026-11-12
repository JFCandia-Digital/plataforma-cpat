import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Solicitud de datos de notificaciones
 *
 *
 */
export const postUploadTransactionService = (filename, oae) => {
    const controller = loadAbort()

    let url = API_BASE + '/carga-masiva/caracterizacion'

    const config = { headers: sessionAuthHeaders({ json: true }) }
    const body = {
        archivo: filename,
        oae_id: oae,
    }
    return {
        call: axios.post(url, body, config),
        controller,
    }
}
