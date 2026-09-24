<script setup>
import ProcessesDialog from './ProcessesDialog.vue'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { createPeriodsService } from '~/services/periods/createPeriods.service'
import { useSessionStore } from '~/stores/session.store'
import  InputCustomDate  from '~/components/Inputs/Date.vue'
import { getProfilesAdapter } from '~/adapters/users/getProfiles.adapter'
import { useAlertsStore } from '~/stores/alerts.store'
import { showApiErrors } from '~/utils/apiErrorMessages'
const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()

const router = useRouter()

const formData = ref({
    nombre: null,
    fecha_inicio: null,
    hora_inicio: null,
    fecha_fin: null,
    hora_fin: null,
    excepcion: false,
    transacciones: true,
    preguntas_deshabilitadas: [],
    perfil_cierre: null,
    nivel_notificacion: null
})
const totalQuestions = ref(0)
const saveError = ref('')
const setTotalQuestions = (total) => {
    totalQuestions.value = total
}

const setFormData = (name, value) => {
    try{
        if (value == '') value = null
        if (name == 'perfil_cierre') {
            formData.value[name] = dataProfiles.value.find((obj) => obj.name == value).id
            // return
        }else if (name == 'nivel_notificacion') {
            formData.value[name] = notificationType.value.find((obj) => obj.name == value).id
            // return
        }else{
            formData.value[name] = value
        }
        validateForm()
    } catch (error) {
        validForm.value = false
    } 
}

const setDisabledQuestions = (disabledQuestions) => {
    formData.value.preguntas_deshabilitadas = disabledQuestions
    validateForm()
}

const dataProfiles = ref([
    { id: 2, name: 'Coordinador de Transformación Digital' },
    { id: 3, name: 'Autoridad Institucional' },
    { id: 1, name: 'Cumplimiento Fase de preparación' }
])

const notificationType = ref([
    { id: 0, name: 'Nivel Central' },
    { id: 1, name: 'Municipios' },
    { id: 2, name: 'Ambos' },
])

const [loadingCreatePeriod, callToFetchCreatePeriod] = useFetchAndLoad()
const createPeriod = () => {
    saveError.value = ''

    const timeStart = String(formData.value.hora_inicio || '').substring(0, 5)
    const timeEnd = String(formData.value.hora_fin || '').substring(0, 5)
    const _form = {
        ...formData.value,
        fecha_inicio: `${formData.value.fecha_inicio}T${timeStart}`,
        fecha_fin: `${formData.value.fecha_fin}T${timeEnd}`,
        excepcion: Boolean(formData.value.excepcion),
        transacciones: Boolean(formData.value.transacciones),
        perfil_cierre: Number(formData.value.perfil_cierre),
        nivel_notificacion: Number(formData.value.nivel_notificacion),
        preguntas_deshabilitadas: formData.value.preguntas_deshabilitadas || [],
    }

    delete _form.hora_fin
    delete _form.hora_inicio

    const fetch = async () =>
        await callToFetchCreatePeriod(createPeriodsService(sessionStore.profile.oae_id, sessionStore.user.rut, sessionStore.profile?.profile?.profile_id, _form))
    const success = (data) => {
        router.push('/management/periods')
        sessionStore.setRoute('/management/periods')
        alertsStore.setAlert({
            type: 'success',
            text: 'El periodo de actualización se ha creado exitosamente',
        })
    }
    const failed = (err) => {
        const messages = showApiErrors(
            alertsStore,
            err,
            'Ha habido un error al crear el periodo de actualización'
        )
        saveError.value = messages.join(' ')
        throw 'ERROR: No se han podido crear el periodo de actualización:: ' + err
    }
    useAsync(fetch, success, failed, () => { })
}

const validForm = ref(false)
const validateForm = () => {
    validForm.value = true
    const { nombre, fecha_inicio, fecha_fin, hora_inicio, hora_fin } = formData.value
    if (!nombre || fecha_inicio == null || fecha_inicio === '' || fecha_fin == null || fecha_fin === '') validForm.value = false
    if (!hora_inicio || !hora_fin) validForm.value = false
    if (fecha_inicio > fecha_fin) validForm.value = false
    if (!formData.value?.perfil_cierre) validForm.value = false
    if (!Number.isInteger(formData.value.nivel_notificacion)) validForm.value = false
}
</script>

<template>
    <v-row>
        <v-col>
            <InputsText 
                :name="'nombre'" 
                :label="'Nombre del periodo'" 
                :event="setFormData" 
                :value="''"
                style="font-weight: 400;"
            ></InputsText>
            <ProcessesDialog 
                :setTotalQuestions="setTotalQuestions" 
                :setDisabledQuestions="setDisabledQuestions"
                :formData="formData" 
            />
            <v-switch 
                v-model="formData.transacciones" 
                class="switch mt-6" 
                label="Mostrar módulo de transacciones"
                color="#007805" inset 
                style="opacity: 1 !important"
            ></v-switch>
        </v-col>
    </v-row>

    <v-row>
        <v-col>
            <TextsSmallTextSection>
                Plazos del periodo
            </TextsSmallTextSection>
        </v-col>
    </v-row>

    <v-row>
        <v-col sm="6">
            <InputCustomDate 
                :type="'date'"  
                :name="'fecha_inicio'" 
                :label="'Fecha de inicio'" 
                :event="setFormData"
                :value="formData?.fecha_inicio"
            ></InputCustomDate>
        </v-col>
        <v-col sm="6">
            <InputCustomDate 
                :enabled="formData?.fecha_inicio" 
                :name="'hora_inicio'" 
                :label="'Hora de inicio'"
                :event="setFormData" 
                :value="formData?.hora_inicio" 
                :type="'time'"
            ></InputCustomDate>
        </v-col>
    </v-row>

    <v-row>
        <v-col sm="6">
            <InputCustomDate  
                :type="'date'" 
                :enabled="formData?.hora_inicio" 
                :name="'fecha_fin'" 
                :label="'Fecha de término'"
                :start="formData?.fecha_inicio" 
                :event="setFormData" 
                :value="formData?.fecha_fin"
            ></InputCustomDate>
        </v-col>
        <v-col sm="6">
            <InputCustomDate 
                :start="`${formData.fecha_inicio}T${formData.hora_inicio}`"  
                :enabled="formData?.fecha_fin" 
                :name="'hora_fin'" 
                :label="'Hora de término'"
                :event="setFormData" 
                :value="formData?.hora_fin" 
                :type="'time'" 
                :initial-date="formData.fecha_fin"
            ></InputCustomDate>
        </v-col>
    </v-row>

    <v-row>
        <v-col>
            <TextsSmallTextSection>
                Perfil responsable de cerrar periodo
            </TextsSmallTextSection>
        </v-col>
    </v-row>
    <v-row>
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
            <TextsSmallTextSection>
                Grupo Institucional a notificar
            </TextsSmallTextSection>
        </v-col>
    </v-row>
    <v-row>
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
            <v-alert
                variant="outlined"
                color="c_error"
                density="comfortable"
                role="alert"
                class="mb-2"
            >
                {{ saveError }}
            </v-alert>
        </v-col>
        <v-col cols="auto"></v-col>
        <v-col cols="auto">
            <InputsBtnPrimaryDisabled v-if="!validForm" :icon="'material-symbols:save-outline'" class="px-4">
                Guardar
            </InputsBtnPrimaryDisabled>
            <InputsBtnPrimary v-if="validForm" :icon="'material-symbols:save-outline'" class="px-4" :event="createPeriod">
                Guardar
            </InputsBtnPrimary>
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

.text .v-label {
    font-weight: 400;
}

.select .v-label {
    font-weight: 400 !important;
}

.radio-module .v-selection-control-group {
    display: flex;
    align-items: center;


}
</style>
