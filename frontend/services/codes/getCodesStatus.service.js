import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 *
 * Estado de la actualización de códigos
 * @returns
 *
 */
export const getCodesStatusService = (oae_id, rut, profile_id, id) => {
    const controller = loadAbort()
    const url = API_BASE + '/actualizacion-codigos/' + id + '/status'
    const config = { headers: sessionAuthHeaders({ oae: oae_id, rut, perfil: profile_id }) }
    return {
        call: axios.get(url, config),
        controller,
    }
}
