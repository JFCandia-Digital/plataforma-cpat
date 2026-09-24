import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders, currentPeriodQuery } from '~~/utils/sessionAuthHeaders'

/**
 * Baja de usuario. Query = ValidateDeleteUser (oae_id, perfil_id).
 */
export const deleteUsersService = (oae_id, rut, user_id, data) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const period = currentPeriodQuery()
    const qs = (period ? period + '&' : '?') + 'perfil_id=' + data.perfil_id + '&oae_id=' + data.oae_id
    const url = env.public.API_USUARIOS + '/usuarios/' + user_id + qs
    return {
        call: axios.delete(url, {
            headers: sessionAuthHeaders({ rut, oae: oae_id }),
        }),
        controller,
    }
}
