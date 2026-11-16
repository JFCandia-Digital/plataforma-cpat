import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 *
 * Actualización de códigos en decodificador
 * @returns
 *
 */
export const updateCodesService = (oae_id, rut, profile_id) => {
    const controller = loadAbort()
    const url = API_BASE + '/actualizacion-codigos'
    const config = { headers: sessionAuthHeaders({ json: true, oae: oae_id, rut, perfil: profile_id }) }
    return {
        call: axios.post(url, {}, config),
        controller,
    }
}
