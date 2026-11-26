import { onMounted, onUnmounted } from 'vue'

// TODO: temporal para probar el cierre por inactividad; volver a 30 * 60 * 1000 (30 minutos)
const INACTIVITY_TIME = 1 * 60 * 1000
const CHECK_TIME = 60 * 1000
const EVENTS = ['mousemove', 'mousedown', 'keydown', 'wheel', 'touchstart', 'scroll']

export const useInactivityWatcher = (logoutCallback) => {
    let ultimaActividad = Date.now()
    let intervalId = null

    const actualizarActividad = () => {
        ultimaActividad = Date.now()
    }

    // Compara contra el reloj real: funciona aunque la pestaña haya estado suspendida.
    const verificar = () => {
        if (Date.now() - ultimaActividad >= INACTIVITY_TIME) logoutCallback()
    }

    const alVolver = () => {
        if (document.visibilityState === 'visible') verificar()
    }

    onMounted(() => {
        intervalId = setInterval(verificar, CHECK_TIME)
        EVENTS.forEach((e) =>
            window.addEventListener(e, actualizarActividad, {
                passive: true,
                capture: true,
            })
        )
        document.addEventListener('visibilitychange', alVolver)
    })

    onUnmounted(() => {
        clearInterval(intervalId)
        EVENTS.forEach((e) => window.removeEventListener(e, actualizarActividad, { capture: true }))
        document.removeEventListener('visibilitychange', alVolver)
    })
}
