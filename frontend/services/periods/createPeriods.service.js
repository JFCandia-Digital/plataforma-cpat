import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders, currentPeriodQuery } from '~~/utils/sessionAuthHeaders'

/**
 * Creación de un periodo de actualización.
 * Body = ValidateCreatePeriods / columnas de cpat.periodos.
 */
export const createPeriodsService = (oae_id, rut, profile_id, data) => {
    const controller = loadAbort()
    const url = API_BASE + '/periodos' + currentPeriodQuery()
    return {
        call: axios.post(url, data, {
            headers: sessionAuthHeaders({
                json: true,
                rut,
                oae: oae_id,
                perfil: profile_id,
            }),
        }),
        controller,
    }
}
