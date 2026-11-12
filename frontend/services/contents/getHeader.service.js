import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Solicitud de datos de notificaciones
 *
 *
 */
export const getHeader = (id) => {
    const controller = loadAbort()
    let url = API_BASE + '/contenidos/ayuda/' + id

    const config = { headers: sessionAuthHeaders() }
    return {
        call: axios.get(url, config).catch((err) => {
            // console.log("error en el service")
            // console.log(err)
        }),
        controller,
    }
}
