import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 * Cambio de perfil del usuario. Body = ValidateModUserProfile.
 */
export const patchProfileService = (profile_id, a_profile_id, user_id, oae_id) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_USUARIOS + '/usuarios/' + user_id
    const headers = sessionAuthHeaders({ json: true })
    const body = {
        oae_id: Number(oae_id ?? headers.oae),
        perfil_id: Number(profile_id),
        a_perfil_id: Number(a_profile_id),
    }
    return {
        call: axios.patch(url, body, { headers }),
        controller,
    }
}
