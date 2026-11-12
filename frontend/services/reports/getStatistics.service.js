import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Solicitud de datos de notificaciones
 *
 */
export const getStatisticsService = (oae_id = 0) => {
    const controller = loadAbort()
    const path = oae_id != null ? `/reports/statistics/` + oae_id : `/reports/statistics`

    let url = API_BASE + path
    const config = { headers: sessionAuthHeaders() }

    return {
        call: axios.get(url, config),
        controller,
    }
}
