import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Eliminar tareas programadas
 *
 *
 */
export const deleteScheduledTasksService = (id) => {
    const controller = loadAbort()
    let url = API_BASE + '/tareas-programadas/tareas/' + id

    const config = { headers: sessionAuthHeaders() }
    return {
        call: axios.delete(url, config),
        controller,
    }
}
