import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders, currentPeriodQuery } from '~~/utils/sessionAuthHeaders'

export const putPeriodsService = (oae_id, rut, profile_id, period_id, data) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_USUARIOS + '/periodos/' + period_id + currentPeriodQuery()
    return {
        call: axios.put(url, data, {
            headers: sessionAuthHeaders({ json: true, rut, oae: oae_id, perfil: profile_id }),
        }),
        controller,
    }
}
