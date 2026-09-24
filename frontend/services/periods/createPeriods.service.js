import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders, currentPeriodQuery } from '~~/utils/sessionAuthHeaders'

/**
 * Creación de un periodo de actualización.
 * Body = ValidateCreatePeriods / columnas de cpat.periodos.
 */
export const createPeriodsService = (oae_id, rut, profile_id, data) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_USUARIOS + '/periodos' + currentPeriodQuery()
    return {
        call: axios.post(url, data, {
            headers: sessionAuthHeaders({ json: true, rut, oae: oae_id, perfil: profile_id }),
        }),
        controller,
    }
}
