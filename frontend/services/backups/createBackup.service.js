import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'

/**
 * Crear punto de recuperación
 * @returns
 *
 */
export const createBackupService = (oae_id, rut, profile_id) => {
    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const url = env.public.API_CARAC + '/caracterizacion/create-backup'
    const config = {
        headers: {
            'Content-Type': 'application/json',
            'oae': oae_id,
            'rut': rut,
            'perfil': profile_id,
            'Authorization': 'Bearer ' + token,
        },
    }
    return {
        call: axios.post(url, {}, config),
        controller,
    }
}
