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
import { exchangeCodeService, getUserInfoService } from '~~/services/auth/auth.service'
import { logoutRedirectService } from '~/services/auth/logoutRedirect.service'

const [loading, callToFetch] = useFetchAndLoad()
const sessionStore = useSessionStore()
const router = useRouter()
const route = useRoute()
const session = ref(null)
// El code es de un solo uso: evita un segundo canje si watcher corre de nuevo mientras el primero está en curso
let exchanging = false

// Mismo cierre que el botón de salir: revoca en el API, cierra ClaveÚnica y termina en /auth/logout → LOGOUT_WEB.
// logoutRedirectService va primero: lee el refresh_token de sessionStorage antes de que removeSession lo borre.
useInactivityWatcher(() => {
    if (!sessionStore.logged) return
    logoutRedirectService()
    sessionStore.removeSession()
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

    const code = process.client && new URLSearchParams(window.location.search).get('code')
    if (!code) {
        router.push('/auth/error')
        throw new Error('ERROR: no se recibió el código de autenticación')
    }
    if (exchanging) return true
    exchanging = true

    const fetch = async () => await callToFetch(exchangeCodeService(code))
    const success = (data) => {
        sessionStore.tokenFormatted({
            token: data.access_token,
            refresh_token: data.refresh_token,
            rut: data.rut,
        })
        getUserInfo()
    }
    const failed = (error) => {
        router.push('/auth/error')
        throw new Error('ERROR: no se pudo canjear el código de autenticación:: ' + error)
    }
    useAsync(fetch, success, failed, () => {})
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
