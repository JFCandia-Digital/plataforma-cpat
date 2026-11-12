import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

export const getNotificationsByIdService = (id) => {
    const controller = loadAbort()
    const url = `${API_BASE}/contenidos/notificaciones/${id}`
    const config = { headers: sessionAuthHeaders() }

    const getNotificacions = () => {
        return axios
            .get(url, config)
            .then((response) => {
                return response.data.items[0]
            })
            .catch((err) => {
                return { items: [], error: err }
            })
    }

    return {
        call: getNotificacions(),
        controller,
    }
}
