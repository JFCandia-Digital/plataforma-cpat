import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 * Carga masiva. Body = ValidateBulkLoad { archivo: *.xlsx }.
 */
export const postUploadUserService = (filename) => {
    const controller = loadAbort()
    const url = API_BASE + '/carga-masiva/usuarios'
    return {
        call: axios.post(
            url,
            { archivo: filename },
            {
                headers: sessionAuthHeaders({ json: true }),
            }
        ),
        controller,
    }
}
