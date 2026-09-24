import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'
/**
 * Solicitud de datos del usuario
 * @returns objeto con nombre y rut
 */
export const getInstitutionbyIdService = (id) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const pathId = id && typeof id === 'object' && 'value' in id ? id.value : id
    const url = env.public.API_USUARIOS + '/instituciones/' + pathId
    const config = {
        headers: sessionAuthHeaders(),
    }
    return {
        call: axios.get(url, config),
        controller,
    }
}
