import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Solicitud de datos de notificaciones
 *
 *
 */
export const getResourceDownloadService = (id, filename, type) => {
    const controller = loadAbort()

    let url = API_BASE + '/contenidos/download_file_url?id=' + id + '&document_type=' + type + '&doc_title=' + filename

    const config = { headers: sessionAuthHeaders() }
    return {
        call: axios.get(url, config),
        controller,
    }
}
