import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

export const getResourcesService = () => {
    const controller = loadAbort()
    const url = `${API_BASE}/contenidos/documentos`
    const config = { headers: sessionAuthHeaders() }

    const sortedResources = () => {
        return axios
            .get(url, config)
            .then((response) => {
                const sortedItems = response.data.items.sort(
                    (a, b) => new Date(b.fecha_actualizacion) - new Date(a.fecha_actualizacion)
                )
                return { items: sortedItems }
            })
            .catch((err) => {
                return { items: [] }
            })
    }

    return {
        call: sortedResources(),
        controller,
    }
}
