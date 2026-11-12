import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Solicitud de datos de notificaciones
 *
 *
 */
export const getRegistersService = (params = {}) => {
    const controller = loadAbort()

    let query_param = { ...params }

    if (!!params.oae_id) {
        query_param.oae_id = params.oae_id.value
    }

    Object.keys(query_param || {}).forEach((k) => (query_param[k] == null || query_param[k] == '') && delete query_param[k])

    let queries = Object.keys(query_param)
        .map((key) => encodeURIComponent(key) + '=' + encodeURIComponent(query_param[key]))
        .join('&')

    queries = '?' + queries

    let url = API_BASE + '/auditoria/registros' + queries

    const config = { headers: sessionAuthHeaders() }
    return {
        call: axios.get(url, config),
        controller,
    }
}
