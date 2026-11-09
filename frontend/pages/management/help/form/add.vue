<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Contenidos']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row justify="center">
                    <v-col cols="12" md="11">
                        <v-form>
                            <TextsTitleSection>Agregar pregunta</TextsTitleSection>
                            <v-row class="my-4" dense>
                                <v-col cols="12">
                                    <p class="my-3">Pregunta</p>
                                    <v-text-field variant="outlined" v-model="question" clear-icon="mdi-close" solo />
                                </v-col>
                                <v-col cols="12">
                                    <p class="my-3">Respuesta</p>
                                    <v-textarea variant="outlined" v-model="answer" auto-grow solo />
                                </v-col>
                            </v-row>
                            <v-row justify="end">
                                <InputsBtnPrimary :event="agregarPregunta"> Guardar </InputsBtnPrimary>
                            </v-row>
                        </v-form>
                    </v-col>
                </v-row>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>

<script setup>
import { ref } from 'vue'
import { useSessionStore } from '~/stores/session.store'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { postFAQService } from '~/services/help/help.service'
import { useAlertsStore } from '~/stores/alerts.store'

const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()
const question = ref('')
const answer = ref('')
const router = useRouter()

const [loadingCreateUser, callToFetchCreateUser] = useFetchAndLoad()
const agregarPregunta = () => {
    const q = String(question.value || '').trim()
    const a = String(answer.value || '').trim()
    if (q.length < 3 || a.length < 3) {
        alertsStore.setAlert({
            type: 'failed',
            text: 'Pregunta y respuesta deben tener al menos 3 caracteres.',
        })
        return
    }
    if (q.length > 255) {
        alertsStore.setAlert({
            type: 'failed',
            text: 'La pregunta no puede superar 255 caracteres.',
        })
        return
    }
    if (a.length > 1300) {
        alertsStore.setAlert({
            type: 'failed',
            text: 'La respuesta no puede superar 1300 caracteres.',
        })
        return
    }
    const body_ = {
        question: q,
        answer: a,
        is_active: true,
    }
    const fetch = async () => await callToFetchCreateUser(postFAQService(body_))
    const success = (res) => {
        router.push('/management/contents')
        sessionStore.setContent('four')

        alertsStore.setAlert({
            type: 'success',
            text: 'Pregunta creada exitosamente',
        })
    }
    const failed = (err) => {
        const raw = err?.response?.data
        const text = raw?.message
            ? typeof raw.message === 'string'
                ? raw.message
                : JSON.stringify(raw.message)
            : 'No se ha podido crear la pregunta'
        alertsStore.setAlert({ type: 'failed', text })
    }
    useAsync(fetch, success, failed, () => {})
}
</script>
