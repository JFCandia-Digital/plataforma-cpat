import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders, usableOaeId } from '~~/utils/sessionAuthHeaders'

export const getComplianceStatus = (oae_id, rut, other_oae_id = null) => {
    const controller = loadAbort()
    const request_oae_id = usableOaeId(other_oae_id != null && other_oae_id !== '' ? other_oae_id : oae_id)
    if (request_oae_id == null) {
        return { call: Promise.resolve({ data: undefined, skipped: true }), controller, skipped: true }
    }
    const env = useRuntimeConfig()
    const url = env.public.API_USUARIOS + '/estado-cumplimiento?oae_id=' + request_oae_id + '&modulo=caracterizacion'
    return {
        call: axios.get(url, {
            headers: sessionAuthHeaders({ rut, oae: request_oae_id }),
        }),
        controller,
    }
}
