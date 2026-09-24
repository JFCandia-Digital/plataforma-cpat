import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { sessionAuthHeaders, currentPeriodQuery } from '~~/utils/sessionAuthHeaders'

export const patchPeriodsOaesDetailService = (oae_id, rut, period_id, data) => {
    const states = [
        { id: 1, name: 'En proceso' },
        { id: 2, name: 'En validación por la autoridad' },
        { id: 3, name: 'Rechazado por la autoridad' },
        { id: 4, name: 'Aprobado por la autoridad' },
        { id: 5, name: 'Enviado por el CTD' },
        { id: 6, name: 'Habilitado por la DGD' },
        { id: 7, name: 'Cerrado por la DGD' },
    ]
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_USUARIOS + '/periodos/' + period_id + '/oaes' + currentPeriodQuery()
    const newData = {
        estado: states.find((obj) => obj.name == data.estado)?.id,
        habilitado: data.habilitado,
        oae_id: data.oae_id,
    }
    return {
        call: axios.patch(url, newData, {
            headers: sessionAuthHeaders({ json: true, rut, oae: oae_id }),
        }),
        controller,
    }
}
