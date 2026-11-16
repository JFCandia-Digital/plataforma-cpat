import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Solicitud de datos de diagnosticos
 *
 *
 */
export const getDiagnosisService = () => {
    const controller = loadAbort()

    let url = API_BASE + '/contenidos/diagnostico'

    const config = { headers: sessionAuthHeaders() }
    return {
        call: axios.get(url, config),
        controller,
    }
}
