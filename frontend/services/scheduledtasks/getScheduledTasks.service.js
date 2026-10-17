import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'

/**
 *
 * Solicitud de datos de las tareas programadas
 * @returns objeto con información de tareas programadas en redis
 *
 */

export const getScheduledTasksService = () => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const id_institution = sessionStore.profile.oae_id
    const rut = sessionStore.user.rut
    const profile_id= sessionStore.profile?.profile?.profile_id       

    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    let url = env.public.API_USUARIOS + '/tareas-programadas/tareas'

    const config = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + token,
            'oae': `${id_institution}`,
            'rut': `${rut}`,
            'perfil':`${profile_id}` ,

        },
    }

    return {
        call: axios.get(url, config),
        controller,
    }
}

export const getCheckHistoricalScheduledTaskService = () => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const id_institution = sessionStore.profile.oae_id
    const rut = sessionStore.user.rut
    const profile_id= sessionStore.profile?.profile?.profile_id       

    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    let url = env.public.API_USUARIOS + '/tareas-programadas/tareas/historico/estado'

    const config = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + token,
            'oae': `${id_institution}`,
            'rut': `${rut}`,
            'perfil':`${profile_id}` ,

        },
    }

    return {
        call: axios.get(url, config),
        controller,
    }
}

export const getCheckNightlyScheduledTaskService = () => {
    const env = useRuntimeConfig()
    const controller = loadAbort()
    const sessionStore = useSessionStore()
    const id_institution = sessionStore.profile.oae_id
    const rut = sessionStore.user.rut
    const profile_id= sessionStore.profile?.profile?.profile_id       

    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    let url = env.public.API_USUARIOS + '/tareas-programadas/tareas/nocturna/estado'

    const config = {
        headers: {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + token,
            'oae': `${id_institution}`,
            'rut': `${rut}`,
            'perfil':`${profile_id}` ,

        },
    }

    return {
        call: axios.get(url, config),
        controller,
    }
}
