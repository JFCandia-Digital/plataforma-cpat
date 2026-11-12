import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Creación de nuevo registro en catalog
 * @returns estado de creación y codigo de registro
 *
 */
export const deleteRecordService = (oae_id, ca_id, rut) => {
    const controller = loadAbort()
    const url = API_BASE + '/caracterizacion/'
    const config = { headers: sessionAuthHeaders({ rut }) }
    return {
        call: axios.delete(url + oae_id + '/' + ca_id, config),
        controller,
    }
}
