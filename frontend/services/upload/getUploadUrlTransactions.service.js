import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Solicitud de datos de notificaciones
 *
 *
 */
export const getUploadUrlTransactionsService = (filename) => {
    const controller = loadAbort()

    let url = API_BASE + '/carga-masiva/carga-archivo/caracterizacion/?archivo=' + filename

    const config = { headers: sessionAuthHeaders() }
    return {
        call: axios.get(url, config),
        controller,
    }
}
