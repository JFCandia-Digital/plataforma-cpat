<script setup>
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { getRecordSchemaService } from '~/services/records/getRecordSchema.service'
import { getRecordSchemaAdapter } from '~/adapters/records/getRecordSchema.adapter'
import { getRecordAnswerService } from '~/services/records/getRecordAnswer.service'
import { getRecordAnswerAdapter } from '~/adapters/records/getRecordAnswer.adapter'
import { getInstructionsByIdService } from '~/services/contents/getInstructionsById.service'
import FormSection from './components/FormSection.vue'
import FormLoading from './components/FormLoading.vue'
import SectionsList from './components/SectionsList.vue'
import PercentStatus from './components/PercentStatus.vue'
import Info from './components/Info.vue'
import { useSessionStore } from '~/stores/session.store'
import { useRecordStore } from '~/stores/record.store'
import { useAlertsStore } from '~/stores/alerts.store'
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'

const sessionStore = useSessionStore()
const recordStore = useRecordStore()
const alertsStore = useAlertsStore()
const router = useRouter()
const route = useRoute()

const isLoading = ref(true)
const ca_id = ref(route.params?.record_code)
const codeOae = ref(sessionStore?.profile.oae_id)
const recordDescription = ref([])
const sectionDescriptions = ref('')
const lastModifiedBy = ref(null)
const profile_id = sessionStore?.profile.profile.profile_id

onBeforeMount(() => {
    if (!(usePolicie('view_records') || usePolicie('edit_records')) || blockedByMissingTeam(sessionStore.period))
        router.push('/auth/access-denied')
    getRecordAnswer()
})

const recordType = [
    { value: 'PA', desc: 'PA no Trámite' },
    { value: 'PT', desc: 'PA Trámite' },
    { value: 'TR', desc: 'Trámite' },
]

const [loadingRecordSchema, callToFetchRecordSchema] = useFetchAndLoad()
const getRecordSchema = () => {
    const fetch = async () =>
        await callToFetchRecordSchema(getRecordSchemaService(ca_id.value, sessionStore.profile.oae_id, sessionStore.user.rut))
    const success = (res) => {
        if (![1, 6, 7].includes(profile_id) && res.id_institucion != codeOae.value) {
            return failed()
        }
        // Las integraciones (PISEE, procedimientos) deben usar la institución del registro,
        // no la del perfil: el admin puede abrir registros de otras instituciones.
        codeOae.value = String(res.id_institucion)

        const data = getRecordSchemaAdapter(res?.preguntas)
        recordStore.setInfo({
            id: ca_id.value,
            type_record: res?.tipo_procedimiento,
            created_at: res?.fecha_creacion,
            update_at: res?.fecha_actualizacion,
            type_record_label: recordType.find((obj) => obj.value == res?.tipo_procedimiento)?.desc,
            code: res.codigo_procedimiento,
            modified_by: lastModifiedBy.value,
            new_record: false,
            state: res?.estado,
            edit_type_record: res?.edicion_tipo_pa_habilitada,
            loadForm: true,
        })
        recordStore.setSchema(res?.preguntas)
        recordStore.setSections(data[0])
        recordStore.setQuestions(data[1])
        recordStore.setAlternatives(data[2])
        recordStore.generateInitialQuestionsDuplicate()
        recordStore.processesActiveQuestions()
        recordStore.setCurrentSection('identificacion')
        isLoading.value = false
        getSectionText()
        getRecordType()
    }
    const failed = (err) => {
        alertsStore.setAlert({
            type: 'failed',
            text: 'Ha habido un error al obtener las preguntas del registro',
        })
        router.push('/records')
        sessionStore.setRoute('/records')
        throw new Error('No se ha podido obtener la estructura del formulario:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const [loadingRecordAnswer, callToFetchRecordAnswer] = useFetchAndLoad()
const getRecordAnswer = () => {
    const fetch = async () =>
        await callToFetchRecordAnswer(getRecordAnswerService(ca_id.value, sessionStore.profile.oae_id, sessionStore.user.rut))
    const success = (res) => {
        const rows = (() => {
            if (Array.isArray(res)) return res
            if (Array.isArray(res?.data)) return res.data
            return []
        })()
        lastModifiedBy.value = rows[0]?.usuario_modificacion ?? null
        const data = getRecordAnswerAdapter(res)
        recordStore.setAnswers(data)
        getRecordSchema()
    }
    const failed = (err) => {
        if (err.response?.status == 404) {
            lastModifiedBy.value = null
            recordStore.setAnswers([])
            getRecordSchema()
            return
        } else {
            alertsStore.setAlert({
                type: 'failed',
                text: 'Ha habido un error al obtener las respuestas del registro',
            })
            router.push('/records')
            sessionStore.setRoute('/records')
            throw new Error('No se han podido obtener las respuestas del formulario:: ' + err)
        }
    }
    useAsync(fetch, success, failed, () => {})
}

const [loadingRecordType, callToFetchRecordType] = useFetchAndLoad()
const getRecordType = () => {
    const fetch = async () => await callToFetchRecordType(getInstructionsByIdService(16))
    const success = (res) => {
        const item = res?.items?.[0]
        if (item?.content) {
            const data = JSON.parse(String(item.content).replaceAll('\n', ''))
            recordDescription.value = data
        }
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido obtener las instituciones:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const [loadingSectionText, callToFetchSectionText] = useFetchAndLoad()

const getSectionText = () => {
    const fetch = async () => await callToFetchSectionText(getInstructionsByIdService(18))
    const success = (res) => {
        const item = res?.items?.[0]
        if (item?.content) {
            let JSON_description = {}
            const data = JSON.parse(String(item.content).replaceAll('\n', ''))
            data.forEach((element) => {
                JSON_description[element.seccion] = element.contenido.replaceAll('\n', '')
            })
            sectionDescriptions.value = JSON_description
        }
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido obtener las instituciones:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <v-container v-if="isLoading" fluid class="pa-0">
        <UtilsUtilityBarLoader />
        <FormLoading />
    </v-container>

    <v-container v-if="!isLoading" fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Nómina de procedimientos y tramitaciones', recordStore.currentSection?.label]" />
        <v-row>
            <v-col :style="'min-width: 290px; max-width: 290px; width: 290px'">
                <info :records="recordDescription" />
            </v-col>
            <v-col :style="'width: calc(100% - 290px)'">
                <percent-status />
            </v-col>
        </v-row>
        <v-row>
            <v-col :style="'min-width: 290px; max-width: 290px; width: 290px'">
                <sections-list />
            </v-col>
            <v-col v-if="!recordStore.loadSection" :style="'width: calc(100% - 290px)'">
                <form-section :code_institution="codeOae" :sections="sectionDescriptions" />
            </v-col>

            <v-col v-else :style="'width: calc(100% - 290px)'">
                <CardsSection>
                    <v-row justify="space-between">
                        <v-col sm="12">
                            <v-skeleton-loader type="article"></v-skeleton-loader>
                            <v-skeleton-loader class="pt-4" type="heading"></v-skeleton-loader>
                            <v-skeleton-loader type="heading"></v-skeleton-loader>
                            <v-skeleton-loader type="heading"></v-skeleton-loader>
                            <v-skeleton-loader type="heading"></v-skeleton-loader>
                            <v-skeleton-loader class="pt-4" type="actions"></v-skeleton-loader>
                        </v-col>
                    </v-row>
                </CardsSection>
            </v-col>
        </v-row>
    </v-container>
</template>
