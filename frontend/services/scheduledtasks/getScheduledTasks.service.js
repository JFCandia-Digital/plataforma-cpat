import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 *
 * Solicitud de datos de las tareas programadas
 * @returns objeto con información de tareas programadas en redis
 *
 */

export const getScheduledTasksService = () => {
    const controller = loadAbort()

    let url = API_BASE + '/tareas-programadas/tareas'

    const config = { headers: sessionAuthHeaders() }

    return {
        call: axios.get(url, config),
        controller,
    }
}

export const getCheckHistoricalScheduledTaskService = () => {
    const controller = loadAbort()

    let url = API_BASE + '/tareas-programadas/tareas/historico/estado'

    const config = { headers: sessionAuthHeaders() }

    return {
        call: axios.get(url, config),
        controller,
    }
}

export const getCheckNightlyScheduledTaskService = () => {
    const controller = loadAbort()

    let url = API_BASE + '/tareas-programadas/tareas/nocturna/estado'

    const config = { headers: sessionAuthHeaders() }

    return {
        call: axios.get(url, config),
        controller,
    }
}
