import { ref, onMounted, onUnmounted } from 'vue';

//45 minutos en milisegundos
const INACTIVITY_TIME = 45 * 60 * 1000;

export const useInactivityWatcher = (logoutCallback) => {
    const ultimaActividad = ref(Date.now());
    let timeoutId = null;

    const resetTimeout = () => {
        clearTimeout(timeoutId);
        timeoutId = setTimeout(() => {
            logoutCallback();
        }, INACTIVITY_TIME);
    };

    const actualizarActividad = () => {
        ultimaActividad.value = Date.now();
        resetTimeout();
    };

    onMounted(() => {
        resetTimeout();
        window.addEventListener('mousemove', actualizarActividad);
        window.addEventListener('keydown', actualizarActividad);
        window.addEventListener('scroll', actualizarActividad);
    });

    onUnmounted(() => {
        clearTimeout(timeoutId);
        window.removeEventListener('mousemove', actualizarActividad);
        window.removeEventListener('keydown', actualizarActividad);
        window.removeEventListener('scroll', actualizarActividad);
    });
}
