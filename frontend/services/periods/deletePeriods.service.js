import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders, currentPeriodQuery } from '~~/utils/sessionAuthHeaders'

export const deletePeriodsService = (oae_id, rut, period_id, profile_id) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_USUARIOS + '/periodos/' + period_id + currentPeriodQuery()
    return {
        call: axios.delete(url, {
            headers: sessionAuthHeaders({ rut, oae: oae_id, perfil: profile_id }),
        }),
        controller,
    }
}
