<script setup>
import moment from '~/utils/customMoment'
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'
import ProcessesDialog from '~/components/management/ProcessesDialog.vue'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { getPeriodsDetailService } from '~/services/periods/getPeriodsDetail.service'
import { getPeriodsDetailAdapter } from '~/adapters/periods/getPeriodsDetail.adapter'
import { useSessionStore } from '~/stores/session.store'
import { putPeriodsService } from '~/services/periods/putPeriods.service'
import { useAlertsStore } from '~/stores/alerts.store'
import { showApiErrors } from '~/utils/apiErrorMessages'

const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()
const saveError = ref('')

const route = useRoute()
const router = useRouter()
const process_id = ref(route.params?.process_id)
const period_start_date = ref('')
const period_end_date = ref('')

onMounted(() => {
    getDataPeriod()
})

const setDisabledQuestions = (disabledQuestions) => {
    formData.value.preguntas_deshabilitadas = disabledQuestions
    periodData.value.disabled_questions = disabledQuestions
    validateForm()
}

const setFormData = (name, value) => {
    if (name == 'fecha_inicio') {
        //formData.value.fecha_fin = ''
        formData.value.fecha_inicio = value
    } else if (name == 'perfil_cierre') {
        formData.value.perfil_cierre = [...dataProfiles.value].find((obj) => obj.name == value)?.id
    } else if (name == 'nivel_notificacion') {
        formData.value.nivel_notificacion = [...notificationType.value].find((obj) => obj.name == value)?.id
    } else {
        formData.value[name] = value
    }
    validateForm()
}

const formData = ref({})

const periodData = ref({})
const [loadingPeriod, callToFetchPeriod] = useFetchAndLoad()
const getDataPeriod = () => {
    const fetch = async () =>
        await callToFetchPeriod(getPeriodsDetailService(sessionStore.profile.oae_id, sessionStore.user.rut, process_id.value))
    const success = (res) => {
        const formatData = getPeriodsDetailAdapter(res)
        period_start_date.value = moment.utc(formatData.start_date).format('YYYY-MM-DD HH:mm')
        period_end_date.value = moment.utc(formatData.end_date).format('YYYY-MM-DD HH:mm')
        periodData.value = formatData

        const [startDate, startTime] = moment.utc(periodData.value.start_date).format('YYYY-MM-DD HH:mm').split(' ')
        const [endDate, endTime] = moment.utc(periodData.value.end_date).format('YYYY-MM-DD HH:mm').split(' ')

        formData.value.nombre = periodData.value.period_name
        formData.value.transacciones = periodData.value.transaction
        formData.value.preguntas_deshabilitadas = periodData.value.disabled_questions
        formData.value.fecha_inicio = startDate
        formData.value.fecha_fin = endDate
        formData.value.perfil_cierre = periodData.value.profile
        formData.value.nivel_notificacion = periodData.value.nivel
        formData.value.hora_inicio = startTime
        formData.value.hora_fin = endTime
    }
    const failed = (err) => {
        throw new Error('ERROR: No se ha podido obtener información del periodo:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const dataProfiles = ref([
    { id: 2, name: 'Coordinador de Transformación Digital' },
    { id: 3, name: 'Autoridad Institucional' },
    { id: 1, name: 'Cumplimiento Fase de preparación' },
])

const notificationType = ref([
    { id: 0, name: 'Nivel Central' },
    { id: 1, name: 'Municipios' },
    { id: 2, name: 'Ambos' },
])

const [loadingPutPeriods, callToFetchPutPeriods] = useFetchAndLoad()
const putPeriods = () => {
    saveError.value = ''

    let fecha_inicio = moment.utc(formData.value.fecha_inicio + ' ' + formData.value.hora_inicio).format('YYYY-MM-DD HH:mm')
    let fecha_fin = moment.utc(formData.value.fecha_fin + ' ' + formData.value.hora_fin).format('YYYY-MM-DD HH:mm')
    let current_date = moment().format('YYYY-MM-DD HH:mm')

    if (period_start_date.value != fecha_inicio) {
        if (current_date > fecha_inicio) {
            saveError.value = 'La fecha de inicio no puede ser menor a la fecha actual'
            alertsStore.setAlert({
                type: 'failed',
                text: saveError.value,
            })
            return
        }
        if (current_date > period_start_date.value) {
            saveError.value = 'El periodo ya inició, no se puede modificar la fecha de inicio'
            alertsStore.setAlert({
                type: 'failed',
                text: saveError.value,
            })
            return
        }
    }

    if (period_end_date.value != fecha_fin) {
        if (current_date > period_end_date.value) {
            saveError.value = 'Periodo cerrado, no se puede modificar la fecha de cierre'
            alertsStore.setAlert({
                type: 'failed',
                text: saveError.value,
            })
            return
        }
        if (current_date > fecha_fin) {
            saveError.value = 'La fecha de cierre no puede ser menor a la fecha actual'
            alertsStore.setAlert({
                type: 'failed',
                text: saveError.value,
            })
            return
        }
    }

    if (!Number.isInteger(formData.value.nivel_notificacion)) {
        saveError.value = 'Seleccione un tipo de institución a notificar'
        alertsStore.setAlert({
            type: 'failed',
            text: saveError.value,
        })
        return
    }

    const formValue = {
        ...formData.value,
        fecha_inicio: `${formData.value.fecha_inicio}T${formData.value.hora_inicio.substring(0, 5)}`,
        fecha_fin: `${formData.value.fecha_fin}T${formData.value.hora_fin.substring(0, 5)}`,
    }

    delete formValue.hora_fin
    delete formValue.hora_inicio

    const fetch = async () =>
        await callToFetchPutPeriods(
            putPeriodsService(
                sessionStore.profile.oae_id,
                sessionStore.user.rut,
                sessionStore.profile?.profile?.profile_id,
                process_id.value,
                formValue
            )
        )
    const success = (data) => {
        router.push('/management/periods')
        sessionStore.setRoute('/management/periods')
        alertsStore.setAlert({
            type: 'success',
            text: 'El periodo se ha actualizado exitosamente',
        })
    }
    const failed = (err) => {
        const messages = showApiErrors(alertsStore, err, 'Ha habido un error al actualizar el periodo')
        saveError.value = messages.join(' ')
        throw new Error('ERROR: No se han podido actualizar el periodo:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const validForm = ref(true)
const validateForm = () => {
    validForm.value = true
    const { nombre, fecha_inicio, fecha_fin } = formData.value
    if (nombre == '' || fecha_inicio == '' || fecha_fin == '') validForm.value = false
    if (fecha_inicio > fecha_fin) validForm.value = false
    if (!formData.value?.perfil_cierre) validForm.value = false
    if (!Number.isInteger(formData.value.nivel_notificacion)) validForm.value = false
}
</script>

<template>
    <div v-if="!Object.keys(periodData).length" class="inline-flex items-center mt-4">
        <v-skeleton-loader type="article"></v-skeleton-loader>
    </div>
    <v-row v-if="Object.keys(periodData).length">
        <v-col>
            <InputsText
                :name="'nombre'"
                :label="'Nombre del periodo'"
                :event="setFormData"
                :value="formData?.nombre"
            ></InputsText>
            <ProcessesDialog :setDisabledQuestions="setDisabledQuestions" :formData="formData" />
            <v-switch
                style="opacity: 1 !important"
                v-model="formData.transacciones"
                class="switch mt-6"
                label="Mostrar módulo de transacciones"
                color="#007805"
                inset
            ></v-switch>
        </v-col>
    </v-row>

    <v-row>
        <v-col>
            <TextsSmallTextSection> Plazos del periodo </TextsSmallTextSection>
        </v-col>
    </v-row>

    <v-row v-if="Object.keys(periodData).length">
        <v-col sm="6">
            <InputsDate
                :type="'date'"
                :name="'fecha_inicio'"
                :label="'Fecha de inicio'"
                :event="setFormData"
                :value="formData?.fecha_inicio"
            ></InputsDate>
        </v-col>
        <v-col sm="6">
            <InputsDate
                :name="'hora_inicio'"
                :label="'Hora de inicio'"
                :event="setFormData"
                :value="formData?.hora_inicio"
                :type="'time'"
            ></InputsDate>
        </v-col>
    </v-row>

    <v-row v-if="Object.keys(periodData).length">
        <v-col sm="6">
            <InputsDate
                :type="'date'"
                :name="'fecha_fin'"
                :label="'Fecha de término'"
                :start="formData?.fecha_inicio"
                :event="setFormData"
                :value="formData?.fecha_fin"
            ></InputsDate>
        </v-col>
        <v-col sm="6">
            <InputsDate
                :start="`${formData.fecha_inicio}T${formData.hora_inicio}`"
                :name="'hora_fin'"
                :label="'Hora de término'"
                :event="setFormData"
                :value="formData?.hora_fin"
                :type="'time'"
                :initial-date="formData.fecha_fin"
            ></InputsDate>
        </v-col>
    </v-row>

    <v-row>
        <v-col>
            <TextsSmallTextSection> Perfil responsable de cerrar periodo </TextsSmallTextSection>
        </v-col>
    </v-row>

    <v-row v-if="Object.keys(periodData).length && dataProfiles.length">
        <v-col>
            <InputsSelect
                :name="'perfil_cierre'"
                :columnName="'id'"
                :columnValue="'name'"
                :items="dataProfiles"
                :label="'Selecciona responsable'"
                :event="setFormData"
                :value="dataProfiles.find((obj) => obj.id == formData?.perfil_cierre)?.name"
            ></InputsSelect>
        </v-col>
    </v-row>

    <v-row>
        <v-col>
            <TextsSmallTextSection> Grupo Institucional a notificar </TextsSmallTextSection>
        </v-col>
    </v-row>

    <v-row v-if="Object.keys(periodData).length && notificationType.length">
        <v-col>
            <InputsSelect
                :name="'nivel_notificacion'"
                :columnName="'id'"
                :columnValue="'name'"
                :items="notificationType"
                :label="'Instituciones a notificar'"
                :event="setFormData"
                :value="notificationType.find((obj) => obj.id == formData?.nivel_notificacion)?.name"
            ></InputsSelect>
        </v-col>
    </v-row>

    <v-row justify="space-between">
        <v-col cols="12" v-if="saveError">
            <v-alert variant="outlined" color="c_error" density="comfortable" role="alert" class="mb-2">
                {{ saveError }}
            </v-alert>
        </v-col>
        <v-col cols="auto"></v-col>
        <v-col cols="auto">
            <InputsBtnPrimary v-if="validForm" :icon="'material-symbols:save-outline'" class="px-4" :event="putPeriods">
                Guardar
            </InputsBtnPrimary>
            <InputsBtnPrimaryDisabled v-if="!validForm" :icon="'material-symbols:save-outline'" class="px-4" :event="putPeriods">
                Guardar
            </InputsBtnPrimaryDisabled>
        </v-col>
    </v-row>
</template>

<style lang="scss">
@use './settings';

.check .v-label {
    font-size: 14px !important;
    font-weight: 700;
    opacity: 1;
    margin-left: 8px;
    opacity: 0.9;
}

.panels .v-expansion-panel-title {
    background-color: var(--bgSecondary);
    border-radius: 17px;
    min-height: 40px !important;
    height: 40px;
    font-weight: 700;
    opacity: 0.8;
}

.panels .v-expansion-panel-title .v-icon--size-default {
    font-size: 18px !important;
}

.panels .v-expansion-panel-title--active {
    opacity: 1 !important;
    background-color: var(--bgSecondary);
    border-radius: 17px !important;
}

.panels .v-expansion-panel-title__overlay {
    background-color: var(--bgSecondary) !important;
    border-radius: 17px !important;
}

.panels .v-expansion-panels {
    background-color: transparent;
}

.panels .v-expansion-panel-text {
    padding: 5px;
}

.panels .v-expansion-panel-text {
    padding: 0;
}

.panels .v-expansion-panel-text__wrapper {
    padding: 10px 10px;
}

.switch .v-label {
    color: #373737 !important;
    font-weight: 500;
    opacity: 1;
}

.switch .v-switch__thumb {
    color: white !important;
}
</style>
