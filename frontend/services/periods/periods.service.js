import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders } from '~~/utils/sessionAuthHeaders'

export const patchPeriodService = (period_id, oae_id) => {
    const controller = loadAbort()
    const url = `${API_BASE}/proceso/periodos/${period_id}/oaes/${oae_id}`
    return {
        call: axios.patch(
            url,
            {},
            {
                headers: sessionAuthHeaders({ json: true, oae: oae_id }),
            }
        ),
        controller,
    }
}
