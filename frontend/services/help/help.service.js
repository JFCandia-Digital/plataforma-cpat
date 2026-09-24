import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

export const getAllFAQService = () => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_CONTENIDOS + '/ayuda/preguntas_frecuentes'
    return {
        call: axios.get(url, { headers: sessionAuthHeaders() }),
        controller,
    }
}

export const getFAQByIdService = (id) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_CONTENIDOS + '/ayuda/preguntas_frecuentes/' + id
    return {
        call: axios.get(url, { headers: sessionAuthHeaders() }),
        controller,
    }
}

export const postFAQService = (body) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_CONTENIDOS + '/ayuda/preguntas_frecuentes'
    const payload = {
        question: body.question,
        answer: body.answer,
        is_active: body.is_active !== false && body.is_active !== 'false',
    }
    return {
        call: axios.post(url, payload, { headers: sessionAuthHeaders({ json: true }) }),
        controller,
    }
}

export const patchFAQService = (body) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_CONTENIDOS + '/ayuda/preguntas_frecuentes/' + body.id
    return {
        call: axios.patch(url, body, { headers: sessionAuthHeaders({ json: true }) }),
        controller,
    }
}

export const patchOrderListFAQService = (body) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_CONTENIDOS + '/ayuda/preguntas_frecuentes'
    return {
        call: axios.patch(url, body, { headers: sessionAuthHeaders({ json: true }) }),
        controller,
    }
}

export const deleteFAQService = (id) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_CONTENIDOS + '/ayuda/preguntas_frecuentes/' + id
    return {
        call: axios.delete(url, { headers: sessionAuthHeaders() }),
        controller,
    }
}
