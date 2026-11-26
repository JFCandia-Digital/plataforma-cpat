<script setup>
import { loginRedirectService } from '~/services/auth/loginRedirect.service'
import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()
definePageMeta({ layout: 'public' })

onBeforeMount(() => {
    sessionStore.removeSession()
    redirectToLogoutWeb().catch(() => {
        // Destino inválido (p. ej. una URL mal escrita): la página se queda aquí, como sin LOGOUT_WEB.
    })
})

/**
 * LOGOUT_WEB del pod, que nginx publica en /runtime-config.json al iniciar (ver nginx.conf).
 * Sin ese archivo (p. ej. `yarn dev`) o con el valor vacío, usa el fijado al compilar (__LOGOUT_WEB__).
 */
const logoutWebUrl = async () => {
    try {
        const response = await fetch('/runtime-config.json', { cache: 'no-store' })
        if (response.ok) {
            const { logoutWeb } = await response.json()
            if (logoutWeb) return logoutWeb
        }
    } catch {
        // Sin configuración en runtime: queda la de compilación.
    }
    return __LOGOUT_WEB__
}

/**
 * Página final del logout: lleva a LOGOUT_WEB.
 * Si no está definida o apunta a esta misma página (loop del 4.0.14), se queda aquí.
 * replace: el botón atrás no vuelve a /auth/logout.
 */
const redirectToLogoutWeb = async () => {
    const logoutWeb = await logoutWebUrl()
    if (!logoutWeb) return
    const target = new URL(logoutWeb, window.location.origin)
    if (target.origin === window.location.origin && target.pathname === window.location.pathname) return
    window.location.replace(target.href)
}
</script>

<template>
    <v-row no-gutters>
        <v-col cols="12" md="6" align-self="center" class="d-flex flex-column mt-0">
            <img src="/img/ups.svg" alt="" />
        </v-col>
        <v-col cols="12" md="6" align-self="center" class="d-flex flex-column mb-10 mt-0 items-center">
            <div class="my-5 text">
                <v-card-text class="title text-c_primary pa-0"> La sesión se ha cerrado correctamente </v-card-text>
                <v-card-text class="px-0"> </v-card-text>
                <InputsBtnPrimary class="btn" :event="loginRedirectService">Ir al home</InputsBtnPrimary>
            </div>
        </v-col>
    </v-row>
</template>

<style scoped>
img {
    width: 100%;
    max-height: 500px;
}
.text {
    align-items: center;
    align-content: center;
    text-align: center;
    max-width: 90%;
}

.title {
    font-size: 24px;
    font-weight: 500;
}
.btn {
    width: 120px;
    text-transform: unset !important;
}

@media only screen and (min-width: 960px) {
    .text {
        align-items: left;
        text-align: left;
    }
    .text {
        max-width: 450px;
    }
    .title {
        font-size: 31px;
    }
}
</style>
