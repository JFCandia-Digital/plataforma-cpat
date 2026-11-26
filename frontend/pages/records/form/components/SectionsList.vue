<script setup>
import { Icon } from '@iconify/vue'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { setRecordAnswerService } from '~/services/records/setRecordAnswer.service'
import { useSessionStore } from '~~/stores/session.store'
import { useRecordStore } from '~/stores/record.store'
import { useAlertsStore } from '~/stores/alerts.store'
const sessionStore = useSessionStore()
const recordStore = useRecordStore()
const alertsStore = useAlertsStore()
const route = useRoute()
const ca_id = ref(route.params?.record_code)
const [loadingSave, callToFetchSave] = useFetchAndLoad()

const selectSection = (item) => {
    //Evitar acción mientras no exista respuesta
    recordStore.setAnimateSection(true)
    recordStore.setCurrentSection(item.name)
    if (recordStore.answersUnsaved) {
        recordStore.setUpdateSection(true)
        saveAnswers()
    }
    setTimeout(() => recordStore.setAnimateSection(false), 250)
}

const saveAnswers = () => {
    const answers = recordStore.answers
    const percent = recordStore.getPercentAnswered
    const oae_id = sessionStore.profile.oae_id
    const rut = sessionStore.user.rut
    const fetch = async () => await callToFetchSave(setRecordAnswerService(ca_id.value, answers, percent, oae_id, rut))
    const success = (res) => {
        recordStore.saveAnswers()
        if (res?.fecha_actualizacion) recordStore.setInfo({ ...recordStore.info, update_at: res.fecha_actualizacion })
        alertsStore.setAlert({
            type: 'success',
            text: 'Preguntas guardadas exitosamente',
        })
        recordStore.setUpdateSection(false)
    }
    const failed = (err) => {
        let msj = [409, 422].includes(err.response.status)
            ? err.response.data.message
            : 'Ha ocurrido un error al guardar las preguntas'
        alertsStore.setAlert({
            type: 'failed',
            text: msj,
        })
        recordStore.setUpdateSection(false)
        throw new Error('ERROR: Error al guardar las respuestas:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const showViewStatus = (item) => {
    if (recordStore.info.new_record) {
        return item?.id < recordStore.currentSection.id
    }
    return item?.name != recordStore.currentSection?.name
}

const getStatusIcon = (item) => {
    if (item.name === 'informacion_adicional') {
        return true
    }

    const questionsSectionActives = recordStore.activeQuestions.filter(
        (obj) => obj.seccion == item.name && !obj?.pregunta?.toLowerCase()?.includes('opcional')
    )

    const answeredQuestions = recordStore.answers.filter((obj) => {
        const isValidQuestion = questionsSectionActives.find((el) => el?.id_pregunta == obj?.id_pregunta)
        if (isValidQuestion != undefined) {
            const picked = Array.isArray(obj.metadata?.id_alternativas_escogidas) ? obj.metadata.id_alternativas_escogidas : []
            const texto = obj.metadata?.texto_libre || ''
            if (obj.id_pregunta === 28) {
                const alt = recordStore.alternatives.find((item) => item.id_alternativa == picked[0])
                return picked.length > 0 && texto != '' && alt?.show
            }
            return picked.length > 0 || texto != ''
        }
    })

    const uniqueAnsweredQuestions = answeredQuestions.reduce((accumulator, currentObject) => {
        if (!accumulator.find((item) => item.id_pregunta === currentObject.id_pregunta)) {
            accumulator.push(currentObject)
        }
        return accumulator
    }, [])

    return questionsSectionActives.length <= uniqueAnsweredQuestions.length
}
</script>

<template>
    <CardsSection class="px-4 py-3">
        <TextsSubtitleSection class="">Menú</TextsSubtitleSection>
        <template v-for="(item, index) of recordStore.sections" :key="index">
            <div
                @click="() => selectSection(item)"
                :style="'height: 40px; margin: 4px 0; border-radius: 16px; font-size: 14px; justify-content: space-between !important'"
                class="text-text px-2 w-100 inline-flex items-center gap-10 cursor-pointer'"
                :class="recordStore.currentSection?.name == item.name && ' bg-softHighlight text-darkText font-bold'"
            >
                <div class="inline-flex items-center gap-10 cursor-pointer">
                    <Icon class="mt-0" :icon="item.icon" :width="24 + sessionStore.size" :height="24 + sessionStore.size"> </Icon>
                    <v-card-text
                        :class="recordStore.currentSection?.name == item.name ? 'font-bold' : 'font-medium'"
                        class="pa-0 ma-0"
                        :style="'font-size: ' + (sessionStore.size + 14) + 'px'"
                    >
                        {{ item.label }}
                    </v-card-text>
                </div>

                <div v-show="showViewStatus(item)">
                    <Icon
                        v-show="getStatusIcon(item)"
                        class="text-c_success"
                        icon="material-symbols:check-circle"
                        :width="24 + sessionStore.size"
                        :height="24 + sessionStore.size"
                    ></Icon>

                    <Icon
                        v-show="!getStatusIcon(item)"
                        class="text-c_warning"
                        icon="ic:round-warning"
                        :width="24 + sessionStore.size"
                        :height="24 + sessionStore.size"
                    ></Icon>
                </div>
            </div>
        </template>
    </CardsSection>
</template>

<style lang="scss">
@use './settings';

.card- {
    height: auto;
}
</style>
