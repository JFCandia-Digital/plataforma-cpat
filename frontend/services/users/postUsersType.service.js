import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 * Destinatarios por perfiles + nivel_notificacion (POST /usuarios/instituciones).
 */
export const postUsersTypeService = (body) => {
    const controller = loadAbort()
    const url = API_BASE + '/usuarios/instituciones'
    return {
        call: axios.post(url, body, {
            headers: sessionAuthHeaders({ json: true }),
        }),
        controller,
    }
}
