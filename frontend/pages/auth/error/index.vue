<script setup>
import { loginRedirectService } from '~/services/auth/loginRedirect.service'
import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()
const route = useRoute()

// El API redirige aquí con ?motivo=state_expirado cuando el login con ClaveÚnica tardó demasiado o se reutilizó
const stateExpirado = computed(() => route.query.motivo === 'state_expirado')

// Con el state vencido se vuelve solo a CPAT (nuevo login) a los 5 segundos
const segundos = ref(5)
let intervalo = null

definePageMeta({ layout: 'public' })

onMounted(() => {
    sessionStore.removeSession()
    if (stateExpirado.value) {
        intervalo = setInterval(() => {
            segundos.value--
            if (segundos.value <= 0) {
                clearInterval(intervalo)
                loginRedirectService()
            }
        }, 1000)
    }
})

onBeforeUnmount(() => clearInterval(intervalo))
</script>

<template>
    <v-row no-gutters>
        <v-col cols="12" md="6" align-self="center" class="d-flex flex-column mt-0">
            <img src="/img/ups.svg" alt="" />
        </v-col>
        <v-col cols="12" md="6" align-self="center" class="d-flex flex-column mb-10 mt-0 items-center">
            <div v-if="stateExpirado" class="my-5 text">
                <v-card-text class="title text-c_primary pa-0"> Tu inicio de sesión expiró </v-card-text>
                <v-card-text class="px-0">
                    Pasó demasiado tiempo desde que comenzaste a ingresar con ClaveÚnica o el enlace ya fue utilizado. Por
                    seguridad debes iniciar sesión nuevamente.
                </v-card-text>
                <v-card-text class="px-0"> Te redirigiremos en {{ segundos }} segundos. </v-card-text>
                <InputsBtnPrimary class="btn" :event="loginRedirectService">Ir al home</InputsBtnPrimary>
            </div>
            <div v-else class="my-5 text">
                <v-card-text class="title text-c_primary pa-0">
                    Al parecer no estás registrado en la plataforma CPAT
                </v-card-text>
                <v-card-text class="px-0">
                    Si eres coordinador(a) de transformación digital escribe a nuestra mesa de
                    <a class="text-c_primary" href="https://digital.gob.cl/contactanos/" target="_blank">ayuda</a>, si necesitas
                    otro perfil contáctate con el o la coordinador(a) de transformación digital de tu institución. Puedes escribir
                    a tramites@digital.gob.cl o llamar a la mesa de ayuda 600 360 33 03
                </v-card-text>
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
