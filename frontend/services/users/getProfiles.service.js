import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 *
 * Solicitud de datos del usuario
 * @returns objeto con nombre y rut
 *
 */
export const getProfilesService = () => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_USUARIOS + '/perfiles'
    const config = {
        headers: sessionAuthHeaders(),
    }
    return {
        call: axios.get(url, config),
        controller,
    }
}
