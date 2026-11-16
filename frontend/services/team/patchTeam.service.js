import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 * Agrega rut al equipo. Body = ValidateGroup.
 */
export const patchTeamService = (oae_id, rut, user_id) => {
    const controller = loadAbort()
    const url = API_BASE + '/grupos'
    return {
        call: axios.patch(
            url,
            { rut: Number(user_id) },
            {
                headers: sessionAuthHeaders({ json: true, rut, oae: oae_id }),
            }
        ),
        controller,
    }
}
