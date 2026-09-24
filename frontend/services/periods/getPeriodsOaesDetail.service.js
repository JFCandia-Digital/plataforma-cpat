import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders, currentPeriodQuery } from '~~/utils/sessionAuthHeaders'

export const getPeriodsOaesDetailService = (oae_id, rut, period_id) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_USUARIOS + '/periodos/' + period_id + '/oaes' + currentPeriodQuery()
    return {
        call: axios.get(url, {
            headers: sessionAuthHeaders({ rut, oae: oae_id }),
        }),
        controller,
    }
}
