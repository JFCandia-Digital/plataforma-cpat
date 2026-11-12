import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 *
 * Actualización masiva de RNT
 * @returns
 *
 */
export const getRntStatusService = (oae_id, rut, profile_id, id) => {
    const controller = loadAbort()
    const url = API_BASE + '/integracion/tramites/' + id + '/status'
    const config = { headers: sessionAuthHeaders({ oae: oae_id, rut, perfil: profile_id }) }
    return {
        call: axios.get(url, config),
        controller,
    }
}
