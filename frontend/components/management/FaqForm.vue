<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Contenidos']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row justify="center">
                    <v-col cols="12" md="11">
                        <v-form>
                            <TextsTitleSection>{{ isEdit ? 'Editar pregunta' : 'Agregar pregunta' }}</TextsTitleSection>
                            <v-row class="my-4" dense>
                                <v-col cols="12">
                                    <p class="my-3">Pregunta</p>
                                    <v-text-field variant="outlined" clear-icon="mdi-close" v-model="question" solo />
                                </v-col>
                                <v-col cols="12">
                                    <p class="my-3">Respuesta</p>
                                    <v-textarea variant="outlined" auto-grow v-model="answer" solo />
                                </v-col>
                            </v-row>
                            <v-row justify="end">
                                <InputsBtnPrimary :event="save"> Guardar </InputsBtnPrimary>
                            </v-row>
                        </v-form>
                    </v-col>
                </v-row>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useSessionStore } from '~/stores/session.store'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { getFAQByIdService, patchFAQService, postFAQService } from '~/services/help/help.service'
import { useAlertsStore } from '~/stores/alerts.store'

/**
 * Formulario de pregunta frecuente. Sin faqId crea una nueva; con faqId la carga y la edita.
 */
const props = defineProps({
    faqId: { type: [String, Number], default: null },
})

const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()
const router = useRouter()

const isEdit = computed(() => props.faqId != null && props.faqId !== '')
const id = ref(null)
const question = ref('')
const answer = ref('')

const [, callToFetch] = useFetchAndLoad()

onMounted(() => {
    if (isEdit.value) getData(props.faqId)
})

const getData = (faqId) => {
    const fetch = async () => await callToFetch(getFAQByIdService(faqId))
    const success = (response) => {
        const row = (response?.data && response.data[0]) || (response?.items && response.items[0]) || response
        id.value = row.id
        question.value = row.question
        answer.value = row.answer
    }
    const failed = () => {
        alertsStore.setAlert({ type: 'failed', text: 'No se ha podido cargar la pregunta' })
    }
    useAsync(fetch, success, failed, () => {})
}

const validationError = (q, a) => {
    if (q.length < 3 || a.length < 3) return 'Pregunta y respuesta deben tener al menos 3 caracteres.'
    if (q.length > 255) return 'La pregunta no puede superar 255 caracteres.'
    if (a.length > 1300) return 'La respuesta no puede superar 1300 caracteres.'
    return null
}

const save = () => {
    const q = String(question.value || '').trim()
    const a = String(answer.value || '').trim()
    const error = validationError(q, a)
    if (error) {
        alertsStore.setAlert({ type: 'failed', text: error })
        return
    }

    const body = { question: q, answer: a, is_active: true }
    const action = isEdit.value ? 'editar' : 'crear'

    // El service dispara la petición al llamarse, así que se crea dentro de fetch.
    const fetch = async () => await callToFetch(isEdit.value ? patchFAQService({ id: id.value, ...body }) : postFAQService(body))
    const success = () => {
        router.push('/management/contents')
        sessionStore.setContent('four')
        alertsStore.setAlert({
            type: 'success',
            text: isEdit.value ? 'Pregunta editada exitosamente' : 'Pregunta creada exitosamente',
        })
    }
    const failed = (err) => {
        const raw = err?.response?.data
        const text = raw?.message
            ? typeof raw.message === 'string'
                ? raw.message
                : JSON.stringify(raw.message)
            : `No se ha podido ${action} la pregunta`
        alertsStore.setAlert({ type: 'failed', text })
    }
    useAsync(fetch, success, failed, () => {})
}
</script>
