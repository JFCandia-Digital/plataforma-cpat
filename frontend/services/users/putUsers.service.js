import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders, currentPeriodQuery } from '~~/utils/sessionAuthHeaders'

/**
 * Edición de usuario. Body = ValidateModUsers (perfil_id del usuario editado, no del operador).
 */
function perfilDesdeUsuario(data) {
    const direct = data?.perfil_id ?? data?.profile_id
    if (direct !== null && direct !== undefined && direct !== '') return Number(direct)
    const roles = Array.isArray(data?.roles) ? data.roles : []
    for (const role of roles) {
        const nested = role?.perfil_id ?? role?.perfiles?.[0]?.perfil_id
        if (nested !== null && nested !== undefined && nested !== '') return Number(nested)
    }
    return null
}

export const putUsersService = (data, newrut) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_USUARIOS + '/usuarios/' + newrut + currentPeriodQuery()
    const body = {
        nombres: data.nombres,
        apellidos: data.apellidos,
        correo: data.correo || undefined,
        estado: data.estado !== false && data.estado !== 'false',
        perfil_id: perfilDesdeUsuario(data),
    }
    return {
        call: axios.put(url, body, {
            headers: sessionAuthHeaders({ json: true }),
        }),
        controller,
    }
}
