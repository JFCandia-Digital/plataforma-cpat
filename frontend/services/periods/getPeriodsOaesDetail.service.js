import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders, currentPeriodQuery } from '~~/utils/sessionAuthHeaders'

export const getPeriodsOaesDetailService = (oae_id, rut, period_id) => {
    const controller = loadAbort()
    const url = API_BASE + '/periodos/' + period_id + '/oaes' + currentPeriodQuery()
    return {
        call: axios.get(url, {
            headers: sessionAuthHeaders({ rut, oae: oae_id }),
        }),
        controller,
    }
}
