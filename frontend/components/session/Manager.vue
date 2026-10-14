<script setup>
/** composables */
import { useAsync } from '~~/composables/useAsync'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useInactivityWatcher } from '~/composables/useInactivityWatcher'

/** store */
import { useSessionStore } from '~/stores/session.store'

/** libraries */
import { useRoute, useRouter } from 'vue-router'

/** services  */
import { getUserInfoService } from '~~/services/auth/auth.service'

const [loading, callToFetch] = useFetchAndLoad()
const sessionStore = useSessionStore()
const router = useRouter()
const route = useRoute()
const session = ref(null)
const access = ref({ token: null, refresh_token: null, rut: null })
const env = useRuntimeConfig()

useInactivityWatcher(() => {
    if (!sessionStore.logged) return
    sessionStore.removeSession()
    window.location.href = env.public.LOGOUT_WEB
})

/** START SESION MANAGER */
onMounted(() => {
    watcher()
})

watch(
    () => route.fullPath,
    () => {
        watcher()
    }
)

/**
 *
 * @returns Administrador de la sesión
 *
 */
const watcher = () => {
    session.value = getSessionStorage()

    if (session.value && session.value != 'undefined' && session.value?.logged) {
        sessionStore.startRefreshInterval()
        return true
    }

    invalidSession()
}

/**
 * @returns Procesa el inicio de sesión */
const invalidSession = async () => {
    if (!validateIsPathname(['/auth/callback'])) return true

    getCallbackAccess()

    if (access.value.token && access.value.rut) {
        sessionStore.tokenFormatted({ token: access.value.token, refresh_token: access.value.refresh_token, rut: access.value.rut })
        getUserInfo()
        return true
    }

    router.push('/auth/error')
    throw new Error('ERROR: TOKEN o RUT no se han procesado correctamente')
}

/**
 * @returns Obtiene información de usuario
 */
const getUserInfo = () => {
    const fetch = async () => await callToFetch(getUserInfoService(sessionStore.user.rut))
    const success = (data) => {
        const userInfoFormatted = sessionStore.userInfoFormatted(data, sessionStore.profile)

        if (userInfoFormatted.profiles.length == 0) {
            router.push('/auth/error')
            throw new Error('ERROR: No se ha podido obtener información de usuario')
        }

        if (userInfoFormatted.profiles.length == 1 && userInfoFormatted.profiles[0].profiles.length == 1) {
            userOnlyOneProfile(userInfoFormatted)
            router.push('/home')
            sessionStore.setRoute('/home')
            return true
        }

        router.push('/auth/profile')
        return true
    }
    const failed = (error) => {
        router.push('/auth/error')
        throw new Error('ERROR: No se ha podido obtener información de usuario:: ' + error)
    }
    useAsync(fetch, success, failed, () => {})
}

/**
 * @returns Asigna automaticamente al usuario el unico perfil que posee
 */
const userOnlyOneProfile = (data) => {
    sessionStore.setProfile({
        oae_id: data.profiles[0].oae_id,
        oae: data.profiles[0].oae,
        profile: {
            profile_id: data.profiles[0].profiles[0].profile_id,
            name: data.profiles[0].profiles[0].name,
            label: data.profiles[0].profiles[0].label,
            policies: data.profiles[0].profiles[0].policies,
            is_first_login: data.profiles[0].profiles[0].is_first_login,
        },
    })
}

/**
 * @returns Obtiene los parametros alojados en la url (token, rut)
 */
const getCallbackAccess = () => {
    const params = process.client && new URLSearchParams(window.location.search)
    access.value.token = params.getAll('token')[0] || null
    access.value.refresh_token = params.getAll('refresh_token')[0] || null
    access.value.rut = params.getAll('rut')[0] || null
}

/**
 * @returns Obtiene la sesion guardada en sessionStorage
 */
const getSessionStorage = () => {
    if (!process.client) return null
    try {
        return JSON.parse(window.sessionStorage.getItem('session'))
    } catch {
        return null
    }
}

/**
 * @returns Valida que la url actual pertenesca a alguno de los pathname ingresados
 */
const validateIsPathname = (paths) => {
    const pathname = process.client && window.location.pathname
    return paths.includes(pathname)
}
</script>

<template></template>
