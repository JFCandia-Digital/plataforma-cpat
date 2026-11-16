import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Obtiene opciones de select input integraciones externas
 * @returns
 *
 */
export const getOptionsService = (oae_id, rut, path) => {
    const controller = loadAbort()
    const url = API_BASE + path
    const config = { headers: sessionAuthHeaders({ oae: oae_id, rut }) }
    return {
        call: axios.get(url, config),
        controller,
    }
}
