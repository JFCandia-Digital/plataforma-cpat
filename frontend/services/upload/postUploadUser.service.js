import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 * Carga masiva. Body = ValidateBulkLoad { archivo: *.xlsx }.
 */
export const postUploadUserService = (filename) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_USUARIOS + '/carga-masiva/usuarios'
    return {
        call: axios.post(url, { archivo: filename }, {
            headers: sessionAuthHeaders({ json: true }),
        }),
        controller,
    }
}
