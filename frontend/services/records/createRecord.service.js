import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 * Alta de PA/TR/PT. Body = FormularioPA (tipo_procedimiento PA|TR|PT).
 */
export const createRecordService = (name, type, oae_id, rut) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_CARAC + '/caracterizacion/' + oae_id
    return {
        call: axios.post(url, {
            nombre_proceso_administrativo: name,
            tipo_procedimiento: type,
        }, {
            headers: sessionAuthHeaders({ json: true, rut, oae: oae_id }),
        }),
        controller,
    }
}
