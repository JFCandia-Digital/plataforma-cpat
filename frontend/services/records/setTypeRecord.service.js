import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

/**
 * Cambia tipo_procedimiento. Body = FormularioPA.
 */
export const setTypeRecordService = (type, oae_id, ca_id, rut) => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_CARAC + '/caracterizacion/' + oae_id + '/' + ca_id
    return {
        call: axios.patch(url, { tipo_procedimiento: type }, {
            headers: sessionAuthHeaders({ json: true, rut, oae: oae_id }),
        }),
        controller,
    }
}
