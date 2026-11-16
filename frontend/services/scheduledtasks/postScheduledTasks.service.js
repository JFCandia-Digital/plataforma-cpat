import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Solicitud de datos del usuario
 * @returns objeto con nombre y rut
 *
 */
export const postSchedulinHistoricalTasks = (body) => {
    const controller = loadAbort()

    let url = API_BASE + '/tareas-programadas/tareas/historico'
    const config = { headers: sessionAuthHeaders({ json: true }) }

    return {
        call: axios.post(url, {}, config),
        controller,
    }
}

/**
 * Programa la tarea nocturna (carga CTD + integraciones)
 */
export const postSchedulingNightlyTask = (body) => {
    const controller = loadAbort()

    let url = API_BASE + '/tareas-programadas/tareas/nocturna'
    const config = { headers: sessionAuthHeaders({ json: true }) }

    return {
        call: axios.post(url, {}, config),
        controller,
    }
}
