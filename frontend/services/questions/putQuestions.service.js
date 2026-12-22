import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 * Edición de institución. Body = ValidateModInstitutions.
 */
export const putQuestionsByIdService = (id, body) => {
    const controller = loadAbort()
    const oae = typeof id === 'object' && id != null ? id.value : id
    const url = API_BASE + '/preguntas/' + oae
    return {
        call: axios.put(url, body, {
            headers: sessionAuthHeaders({ json: true }),
        }),
        controller,
    }
}
