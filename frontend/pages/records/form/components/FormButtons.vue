<script setup>
import { Icon } from '@iconify/vue'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { setRecordAnswerService } from '~/services/records/setRecordAnswer.service'
import { useRecordStore } from '~/stores/record.store'
import { useSessionStore } from '~/stores/session.store'
import { useAlertsStore } from '~/stores/alerts.store'
const recordStore = useRecordStore()
const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()
const router = useRouter()
const route = useRoute()

const exitDialog = ref(false)
const finishDialog = ref(false)

const ca_id = ref(route.params?.record_code)

const onPrev = () => {
    recordStore.setAnimateSection(true)
    recordStore.setCurrentSection(recordStore.currentSection.prev)
    setTimeout(() => {
        window.scrollTo({ top: 0, behavior: 'smooth' })
        recordStore.setAnimateSection(false)
    }, 300)
    if (recordStore.answersUnsaved)
        saveAnswers({
            answers: recordStore.answers,
            percent: recordStore.getPercentAnswered,
        })
}

const onExitDialog = (name, value) => {
    if (!recordStore.answersUnsaved) {
        onDiscard()
        return
    }
    exitDialog.value = true
}

// El backend rechaza el guardado si falta el Nombre (pregunta 2).
const hasRecordName = () => {
    const answer = recordStore.answers.find((obj) => obj?.id_pregunta === 2)
    return String(answer?.metadata?.texto_libre ?? '').trim() !== ''
}

const warnMissingName = () => {
    alertsStore.setAlert({
        type: 'failed',
        text: 'El nombre del registro es obligatorio. Complétalo en la sección Identificación antes de guardar.',
    })
    recordStore.setCurrentSection('identificacion')
    window.scrollTo({ top: 0, behavior: 'smooth' })
}

const goToRecords = () => {
    recordStore.removeRecord()
    sessionStore.setRoute('/records')
    router.push('/records')
}

const onExit = () => {
    exitDialog.value = false
    if (!hasRecordName()) return warnMissingName()
    // Solo se limpia el registro y se sale cuando el guardado fue exitoso.
    saveAnswers({ answers: recordStore.answers, percent: recordStore.getPercentAnswered }, goToRecords)
}

const onDiscard = () => {
    router.push('/records')
    sessionStore.setRoute('/records')
    recordStore.removeRecord()
}

const onNext = () => {
    if (recordStore.answersUnsaved) recordStore.setUpdateSection(true)
    recordStore.setAnimateSection(true)
    recordStore.setCurrentSection(recordStore.currentSection.next)
    setTimeout(() => {
        window.scrollTo({ top: 0, behavior: 'smooth' })
        recordStore.setAnimateSection(false)
    }, 300)
    if (recordStore.answersUnsaved)
        saveAnswers({
            answers: recordStore.answers,
            percent: recordStore.getPercentAnswered,
        })
}

const onFinishDialog = (name, value) => {
    finishDialog.value = true
}

const onFinish = () => {
    finishDialog.value = false
    if (!hasRecordName()) return warnMissingName()
    saveAnswers({ answers: recordStore.answers, percent: recordStore.getPercentAnswered }, goToRecords)
}
const [loadingSave, callToFetchSave] = useFetchAndLoad()
const saveAnswers = ({ answers, percent }, fn_1 = null, fn_2 = null) => {
    const fetch = async () =>
        await callToFetchSave(
            setRecordAnswerService(ca_id.value, answers, percent, sessionStore.profile.oae_id, sessionStore.user.rut)
        )
    const success = (res) => {
        recordStore.saveAnswers()
        if (res?.fecha_actualizacion) recordStore.setInfo({ ...recordStore.info, update_at: res.fecha_actualizacion })
        fn_1 && fn_1()
        fn_2 && fn_2()
        alertsStore.setAlert({
            type: 'success',
            text: 'Preguntas guardadas exitosamente',
        })
        recordStore.setUpdateSection(false)
    }
    const failed = (err) => {
        // console.log("Error: ", err)
        let msj = [409, 422].includes(err?.response?.status)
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
</script>

<template>
    <div class="d-flex flex-row">
        <InputsBtnSecondary
            class="mb-2 mr-2"
            v-if="recordStore.currentSection?.prev"
            :loading="loadingSave"
            :disabled="loadingSave"
            :event="onPrev"
            icon="material-symbols:arrow-back"
        >
            Atras
        </InputsBtnSecondary>
    </div>
    <div class="d-flex flex-wrap gap-10">
        <InputsBtnTerciary
            :disabled="loadingSave"
            :loading="loadingSave"
            :event="onDiscard"
            :icon="
                recordStore.getPercentAnswered !== 'NaN' && usePolicie('edit_records')
                    ? 'mdi:trash-can-outline'
                    : 'material-symbols:arrow-back'
            "
        >
            {{ recordStore.getPercentAnswered !== 'NaN' && usePolicie('edit_records') ? 'Descartar' : 'Volver a registros' }}
        </InputsBtnTerciary>

        <v-dialog v-model="exitDialog" width="600">
            <template v-slot:activator="{ props }">
                <InputsBtnSecondary
                    v-if="recordStore.getPercentAnswered !== 'NaN' && usePolicie('edit_records')"
                    :loading="loadingSave"
                    :disabled="loadingSave"
                    :event="onExitDialog"
                    icon="material-symbols:save-outline"
                >
                    Guardar y salir
                </InputsBtnSecondary>
            </template>
            <v-card class="py-2 text-text">
                <v-card-text :style="'font-size: 18px !important; font-weight: 500;'">
                    ¿Estás seguro de querer salir del registro?
                </v-card-text>
                <v-divider></v-divider>
                <v-card-text class="my-8 w-100 text-center">
                    Al presionar "Salir" los cambios realizados se guardarán</v-card-text
                >
                <v-card-actions>
                    <v-spacer></v-spacer>
                    <InputsBtnSecondary class="px-4" :event="() => (exitDialog = false)"> Cancelar </InputsBtnSecondary>
                    <InputsBtnPrimary class="px-4" :event="onExit"> Salir</InputsBtnPrimary>
                </v-card-actions>
            </v-card>
        </v-dialog>
        <InputsBtnPrimary
            v-if="recordStore.currentSection?.next && recordStore.getPercentAnswered !== 'NaN' && usePolicie('edit_records')"
            :disabled="loadingSave"
            :loading="loadingSave"
            :event="onNext"
            icon="gridicons:arrow-right"
        >
            Guardar y continuar
        </InputsBtnPrimary>
        <v-dialog v-model="finishDialog" width="600">
            <template v-slot:activator="{ props }">
                <InputsBtnPrimary
                    v-if="
                        !recordStore.currentSection?.next &&
                        recordStore.getPercentAnswered !== 'NaN' &&
                        usePolicie('edit_records')
                    "
                    :disabled="loadingSave"
                    :loading="loadingSave"
                    :event="onFinishDialog"
                    icon="material-symbols:check-circle-outline"
                >
                    Finalizar
                </InputsBtnPrimary>
            </template>
            <v-card class="py-2 text-text">
                <v-card-text
                    v-show="recordStore.getPercentAnswered != '100.0'"
                    :style="'font-size: 18px !important; font-weight: 500;'"
                >
                </v-card-text>
                <v-card-text
                    v-show="recordStore.getPercentAnswered == '100.0'"
                    :style="'font-size: 18px !important; font-weight: 500;'"
                >
                    El registro se ha completado con exito
                </v-card-text>
                <v-divider></v-divider>
                <v-card-text v-show="recordStore.getPercentAnswered == '100.0'" class="my-8 w-100 text-center">
                    Al presionar "Finalizar" los cambios realizados se guardarán</v-card-text
                >
                <div class="py-5 px-10 flex" v-show="recordStore.getPercentAnswered != '100.0' && !loadingSave">
                    <v-card-text class="text-center pb-10">Las siguientes preguntas no han sido contestadas</v-card-text>
                    <div class="flex body" style="max-height: 200px; overflow-y: scroll">
                        <template v-for="(item, index) of recordStore.getQuestionWithoutAnswer" :key="index">
                            <div v-show="item.valid" class="inline-flex items-center self-center">
                                <Icon
                                    class="text-c_warning"
                                    icon="mingcute:warning-line"
                                    :width="18 + sessionStore.size"
                                    :height="18 + sessionStore.size"
                                ></Icon>
                                <v-card-text class="pa-0 px-1 mx-1 mt-1" :style="'font-size:' + (12 + sessionStore.size) + 'px'">
                                    {{ item.msg }}
                                </v-card-text>
                            </div>
                        </template>
                    </div>
                </div>
                <v-card-actions>
                    <v-spacer></v-spacer>
                    <InputsBtnSecondary class="px-4" :event="() => (finishDialog = false)"> Cancelar </InputsBtnSecondary>
                    <InputsBtnPrimary class="px-4" :event="onFinish"> Finalizar</InputsBtnPrimary>
                </v-card-actions>
            </v-card>
        </v-dialog>
    </div>
</template>

<style lang="scss">
@use './settings';

.body::-webkit-scrollbar {
    background-color: transparent !important;
    width: 6px !important;
}

.body::-webkit-scrollbar-thumb {
    background-color: #999 !important;
    border-radius: 5px;
}
</style>
