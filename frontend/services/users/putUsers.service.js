import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders, currentPeriodQuery } from '~~/utils/sessionAuthHeaders'

/**
 * Edición de usuario. Body = ValidateModUsers (perfil_id del usuario editado, no del operador).
 */
export const putUsersService = (data, newrut) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_USUARIOS + '/usuarios/' + newrut + currentPeriodQuery()
    const body = {
        nombres: data.nombres,
        apellidos: data.apellidos,
        correo: data.correo,
        estado: data.estado !== false && data.estado !== 'false',
        perfil_id: Number(data.perfil_id ?? data.profile_id),
    }
    return {
        call: axios.put(url, body, {
            headers: sessionAuthHeaders({ json: true }),
        }),
        controller,
    }
}
