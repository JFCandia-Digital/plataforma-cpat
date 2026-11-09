<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Contenidos']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row justify="center">
                    <v-col cols="12" md="11">
                        <v-form>
                            <TextsTitleSection>Editar pregunta</TextsTitleSection>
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
                                <InputsBtnPrimary :event="updateResource"> Guardar </InputsBtnPrimary>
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
import { getFAQByIdService, patchFAQService } from '~/services/help/help.service'
import { useAlertsStore } from '~/stores/alerts.store'

const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()

const id = ref(null)
const question = ref('')
const answer = ref('')
const router = useRouter()
const route = useRoute()
const resource_id = ref(route.params?.faq_id)

onMounted(() => {
    getData(resource_id.value)
})

const [loadingCreateUser, callToFetchCreateUser] = useFetchAndLoad()
const getData = (id_) => {
    const fetch = async () => await callToFetchCreateUser(getFAQByIdService(id_))
    const success = (response) => {
        const row = (response?.data && response.data[0]) || (response?.items && response.items[0]) || response
        id.value = row.id
        question.value = row.question
        answer.value = row.answer
    }
    const failed = (err) => {
        alertsStore.setAlert({
            type: 'failed',
            text: 'No se ha podido cargar la pregunta',
        })
    }
    useAsync(fetch, success, failed, () => {})
}

const updateResource = () => {
    const body_ = {
        id: id.value,
        question: question.value,
        answer: answer.value,
        is_active: true,
    }

    const fetch = async () => await callToFetchCreateUser(patchFAQService(body_))
    const success = (res) => {
        router.push('/management/contents')
        sessionStore.setContent('four')

        alertsStore.setAlert({
            type: 'success',
            text: 'Pregunta editada exitosamente',
        })
    }
    const failed = (err) => {
        const raw = err?.response?.data
        const text = raw?.message
            ? typeof raw.message === 'string'
                ? raw.message
                : JSON.stringify(raw.message)
            : 'No se ha podido editar la pregunta'
        alertsStore.setAlert({ type: 'failed', text })
    }
    useAsync(fetch, success, failed, () => {})
}
</script>
