
import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'

/**
 *
 * Retorna una lista de OAE del cúal el RUT es admin
 * @returns objeto con nombre y rut
 *
 */
/** Admin / invitado general / invitado ministerial. Cualquier otro perfil recibe 403 NotAdminError. */
export const FILTRO_PA_PROFILE_IDS = [1, 6, 7]

export const getRecordsOAE = () => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const profile_id = Number(sessionStore.profile?.profile?.profile_id)
    if (!FILTRO_PA_PROFILE_IDS.includes(profile_id)) {
        return { call: Promise.resolve({ data: [] }), controller }
    }
    const id_institution = sessionStore.profile.oae_id
    const rut = sessionStore.user.rut
    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    let url = env.public.API_CARAC + '/caracterizacion/filtro-pa'

    const config = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + token,
            'oae': `${id_institution}`,
            'rut': `${rut}`,
            'perfil':`${sessionStore.profile?.profile?.profile_id }`,
        },
    }

    return {
        call: axios.get(url, config),
        controller,
    }
}
