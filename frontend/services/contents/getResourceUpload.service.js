import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Solicitud de datos de notificaciones
 *
 *
 */
export const getResourceUploadService = (id, format = 'pdf') => {
    const controller = loadAbort()

    let url = API_BASE + '/contenidos/upload_file_url?id=' + id + '&document_type=' + format

    const config = { headers: sessionAuthHeaders() }
    return {
        call: axios.get(url, config),
        controller,
    }
}

export const uploadFileService = (url, file) => {
    const controller = loadAbort()
    //const formData = new FormData()

    //formData.append('file', file)
    const config = {
        headers: {},
    }
    return {
        call: axios.put(url, file, config),
        controller,
    }
}
