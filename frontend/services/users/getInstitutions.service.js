import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Solicitud de datos del usuario
 * @returns objeto con nombre y rut
 *
 */
export const getInstitutionsService = () => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_USUARIOS + '/instituciones'
    const config = {
        headers: sessionAuthHeaders(),
    }
    return {
        call: axios.get(url, config),
        controller,
    }
}

export const getNoInstitutionsService = () => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_USUARIOS + '/instituciones?ministerio=no'
    const config = {
        headers: sessionAuthHeaders(),
    }
    return {
        call: axios.get(url, config),
        controller,
    }
}
