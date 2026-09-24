import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders, currentPeriodQuery } from '~~/utils/sessionAuthHeaders'

function asCreateUserBody(data) {
    const rutRaw = String(data.rut ?? '')
        .replace(/\./g, '')
        .replace(/\s/g, '')
        .split('-')[0]
    const dv = String(data.digito_verificador ?? '').trim().slice(-1)
    return {
        rut: Number(rutRaw),
        digito_verificador: dv,
        nombres: data.nombres,
        apellidos: data.apellidos,
        correo: data.correo,
        oae_id: Number(data.oae_id),
        perfil_id: Number(data.perfil_id ?? data.profile_id),
        estado: data.estado !== false && data.estado !== 'false',
    }
}

/**
 * Alta de usuario. Body = ValidateCreateUsers.
 */
export const postUsersService = (data) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_USUARIOS + '/usuarios/' + currentPeriodQuery()
    return {
        call: axios.post(url, asCreateUserBody(data), {
            headers: sessionAuthHeaders({ json: true }),
        }),
        controller,
    }
}
