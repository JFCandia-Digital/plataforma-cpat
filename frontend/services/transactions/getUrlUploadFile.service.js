import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
import { useSessionStore } from '~~/stores/session.store'

/**
 *
 * Solicitud de url de archivo para descarga
 * @returns url
 *
 */
export const getUrlUploadFileService = (name) => {
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const id_institution = sessionStore.transactionfilter
    const url = API_BASE + '/transacciones/uploadurl'
    const param = '&oae_id=' + id_institution

    const config = { headers: sessionAuthHeaders() }
    return {
        call: axios.get(url + '?nombre_original=' + name + param, config),
        controller,
    }
}

export const uploadFileService = (url, file) => {
    const controller = loadAbort()
    const formData = new FormData()
    formData.append('file', file)
    const config = {
        headers: {
            'Content-Type': 'multipart/form-data',
        },
    }
    return {
        call: axios.put(url, formData, config),
        controller,
    }
}

export const getUploadFileStatusService = (transaction_uuid) => {
    const controller = loadAbort()
    const sessionStore = useSessionStore()

    const id_institution = sessionStore.transactionfilter
    const url = API_BASE + '/transacciones/validacion'
    const param = '&oae_id=' + id_institution
    const config = { headers: sessionAuthHeaders() }
    return {
        call: axios.get(url + '?nombre_archivo=' + transaction_uuid + param, config),
        controller,
    }
}
