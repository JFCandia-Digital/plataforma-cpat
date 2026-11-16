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
export const getUrlDownloadFileService = () => {
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const id_institution = sessionStore.transactionfilter

    const url = API_BASE + '/transacciones/descargas/template_transaccion'
    const param = '?oae_id=' + id_institution

    const config = { headers: sessionAuthHeaders() }
    return {
        call: axios.get(url + param, config),
        controller,
    }
}
