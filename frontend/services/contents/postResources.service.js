import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 * Alta de documento. Body = Documento (title, doc_description, publication_date, document_size_mb).
 */
export const postResourcesService = (body) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_CONTENIDOS + '/contenidos/documentos'
    return {
        call: axios.post(url, body, {
            headers: sessionAuthHeaders({ json: true }),
        }),
        controller,
    }
}
