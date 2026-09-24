import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 * Sync de instituciones. POST /instituciones no valida body.
 */
export const postInstitutionsService = () => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_USUARIOS + '/instituciones/'
    return {
        call: axios.post(url, {}, {
            headers: sessionAuthHeaders({ json: true }),
        }),
        controller,
    }
}
