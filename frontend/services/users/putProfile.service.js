import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 * Permisos de un perfil. Body = lista de ValidateModProfiles.
 */
export const putProfileService = (profile_id, data) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_USUARIOS + '/perfiles/' + profile_id
    const body = data.map((obj) => ({
        agregar: obj.create,
        borrar: obj.soft_delete,
        eliminar: obj.delete,
        descargar: obj.download,
        editar: obj.edit,
        modulo_id: obj.domain_id,
        validar_enviar: obj.valid_to_send,
        ver: obj.view,
    }))
    return {
        call: axios.put(url, body, {
            headers: sessionAuthHeaders({ json: true }),
        }),
        controller,
    }
}
