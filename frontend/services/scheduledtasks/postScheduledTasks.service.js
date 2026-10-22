import axios from 'axios'
import { loadAbort } from '~~/utils/loadAbort.utility'
import { useSessionStore } from '~~/stores/session.store'
/**
 *
 * Solicitud de datos del usuario
 * @returns objeto con nombre y rut
 *
 */
export const postSchedulinHistoricalTasks = (body) => {
    const controller = loadAbort()
    const env = useRuntimeConfig()
    const sessionStore = useSessionStore()
    const id_institution = sessionStore.profile.oae_id
    const rut = sessionStore.user.rut
    const profile_id= sessionStore.profile?.profile?.profile_id       

    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    let url = env.public.API_USUARIOS + '/tareas-programadas/tareas/historico'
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
        call: axios.post(url, {}, config),
        controller,
    }
}

/**
 * Programa la tarea nocturna (carga CTD + integraciones)
 */
export const postSchedulingNightlyTask = (body) => {
    const controller = loadAbort()
    const env = useRuntimeConfig()
    const sessionStore = useSessionStore()
    const id_institution = sessionStore.profile.oae_id
    const rut = sessionStore.user.rut
    const profile_id= sessionStore.profile?.profile?.profile_id       

    const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
    let url = env.public.API_USUARIOS + '/tareas-programadas/tareas/nocturna'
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
        call: axios.post(url, {}, config),
        controller,
    }
}