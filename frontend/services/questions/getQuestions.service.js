import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 *
 * Solicitud de datos de las tareas programadas
 * @returns objeto con información de tareas programadas en redis
 *
 */

export const getQuestionsService = () => {
    const controller = loadAbort()

    let url = API_BASE + '/preguntas'

    const config = { headers: sessionAuthHeaders() }

    return {
        call: axios.get(url, config),
        controller,
    }
}

export const getQuestionsByIdService = (id) => {
    const controller = loadAbort()

    let url = API_BASE + '/preguntas/' + id

    const config = { headers: sessionAuthHeaders() }

    return {
        call: axios.get(url, config),
        controller,
    }
}
