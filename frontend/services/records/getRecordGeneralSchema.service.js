import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Solicitud de formulario de preguntas
 * @returns objeto con preguntas del formulario de catalogo
 *
 */
export const getRecordGeneralSchemaService = (oae_id, rut) => {
    const controller = loadAbort()
    let url = API_BASE + '/caracterizacion/formulario/pregunta'
    const config = { headers: sessionAuthHeaders({ rut }) }
    return {
        call: axios.get(url, config),
        controller,
    }
}
