import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Solicitud de datos de notificaciones
 *
 */
export const getStatisticsService = (oae_id) => {
    // console.log("Llegue aca ", oae_id)

    const controller = loadAbort()
    const path = `/reports/statistics/general/` + oae_id

    let url = API_BASE + path
    const config = { headers: sessionAuthHeaders() }

    return {
        call: axios.get(url, config),
        controller,
    }
}
