import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Solicitud de datos de notificaciones
 *
 */
export const getReportsService = (hasDocument = 'true', oae_id = 0, isAdmin = false) => {
    const controller = loadAbort()
    const path = getFullPath(hasDocument, oae_id, isAdmin)

    let url = API_BASE + path

    const config = { headers: sessionAuthHeaders() }

    return {
        call: axios.get(url, config),
        controller,
    }
}

const getFullPath = (document, filter, isAdmin) => {
    let initialPath = document === 'true' ? `/reports?document=${document}&cache=false` : `/reports?document=${document}`
    if (Boolean(filter)) {
        initialPath = initialPath + `&oaeId=${filter}&cache=false`
    }
    if (isAdmin) {
        initialPath = initialPath + `&isAdmin=${isAdmin}&cache=false`
    }
    return initialPath
}
