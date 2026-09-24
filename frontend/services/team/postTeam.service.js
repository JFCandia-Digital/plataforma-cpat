import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 * /grupos no expone POST (solo GET/DELETE/PATCH). PATCH = ValidateGroup { rut }.
 */
export const postTeamService = (oae_id, rut) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_USUARIOS + '/grupos'
    return {
        call: axios.patch(url, { rut: Number(rut) }, {
            headers: sessionAuthHeaders({ json: true, oae: oae_id }),
        }),
        controller,
    }
}
