import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 *
 * Actualización masiva de RNT
 * @returns
 *
 */
export const downloadRntService = (oae_id, rut, profile_id) => {
    const controller = loadAbort()
    const url = API_BASE + '/integracion/tramites'
    const config = { headers: sessionAuthHeaders({ json: true, oae: oae_id, rut, perfil: profile_id }) }
    return {
        call: axios.post(url, {}, config),
        controller,
    }
}
