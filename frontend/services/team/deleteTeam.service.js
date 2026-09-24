import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 * Quita un rut del equipo. Query = ValidateGroup (rut, perfil_id).
 */
export const deleteTeamService = (oae_id, rut, user_id, perfil) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_USUARIOS + '/grupos?rut=' + user_id + '&perfil_id=' + perfil
    return {
        call: axios.delete(url, {
            headers: sessionAuthHeaders({ rut, oae: oae_id }),
        }),
        controller,
    }
}
