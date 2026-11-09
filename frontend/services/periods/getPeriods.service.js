import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders, currentPeriodQuery } from '~~/utils/sessionAuthHeaders'

export const getPeriodsService = (oae_id, rut) => {
    const controller = loadAbort()
    const url = API_BASE + '/periodos' + currentPeriodQuery()
    return {
        call: axios.get(url, {
            headers: sessionAuthHeaders({ rut, oae: oae_id }),
        }),
        controller,
    }
}
