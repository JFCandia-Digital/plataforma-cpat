<script setup>
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'
import { getQuestionsByIdService } from '~/services/questions/getQuestions.service'
import { putQuestionsByIdService } from '~/services/questions/putQuestions.service'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useRouter } from '#imports'
import { useAlertsStore } from '~/stores/alerts.store'
import { useSessionStore } from '~/stores/session.store'
import { getQuestionsAdapter } from '~/adapters/questions/getQuestions.adapter'
import ConfirmDeleteDialog from '~/components/management/ConfirmDeleteDialog.vue'

const sessionStore = useSessionStore()
const route = useRoute()
const router = useRouter()
const alertsStore = useAlertsStore()
const id_pregunta = ref(route.params?.id_pregunta)

// Mismos máximos que ValidateQuestion en el backend
const MAX_PREGUNTA = 150
const MAX_TOOLTIP = 500
const MAX_DESCRIPCION_API = 1500

const questionData = ref({})

onMounted(() => {
    setTimeout(() => getData(), 500)
})

const [loading, callToFetch] = useFetchAndLoad()

onBeforeMount(() => {
    // Solo administrador (perfil 1)
    if (readSessionProfileId() !== 1 || !usePolicie('view_management') || blockedByMissingTeam(sessionStore.period))
        router.push('/auth/access-denied')
})

const getData = () => {
    const fetch = async () => await callToFetch(getQuestionsByIdService(id_pregunta.value))
    const success = (res) => {
        // Mismo adapter que la tabla: fecha_actualizacion llega como fecha (moment)
        questionData.value = getQuestionsAdapter([res])[0]
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido obtener pregunta por id:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const backPage = () => {
    router.push('/management/questions')
}

const showError = (text) => alertsStore.setAlert({ type: 'failed', text })

/** Muestra el error y devuelve null, para cortar la validación con un solo return. */
const fail = (text) => {
    showError(text)
    return null
}

const confirmDialog = ref(false)
const pendingBody = ref(null)

/** Valida el formulario; devuelve el body del PUT o null si hay un error (ya avisado). */
const buildBody = () => {
    // Sin espacios al inicio ni al final; si solo tenía espacios, queda null (igual que en el backend)
    const limpiar = (valor) => (typeof valor === 'string' ? valor.trim() || null : (valor ?? null))
    const pregunta = limpiar(questionData.value.pregunta)
    const tooltip = limpiar(questionData.value.tooltip_descripcion)
    const descripcionApi = limpiar(questionData.value.descripcion_api)

    if (!pregunta) return fail('La pregunta es obligatoria.')
    if (pregunta.length > MAX_PREGUNTA) return fail(`La pregunta no puede superar ${MAX_PREGUNTA} caracteres.`)
    if (tooltip && tooltip.length > MAX_TOOLTIP) return fail(`El tooltip no puede superar ${MAX_TOOLTIP} caracteres.`)
    if (descripcionApi && descripcionApi.length > MAX_DESCRIPCION_API)
        return fail(`La descripción API no puede superar ${MAX_DESCRIPCION_API} caracteres.`)

    return {
        pregunta,
        tooltip_descripcion: tooltip,
        descripcion_api: descripcionApi,
        activo: questionData.value.activo === true,
    }
}

/** Botón Guardar: valida primero y, si está todo bien, pide confirmación. */
const saveQuestions = () => {
    const body = buildBody()
    if (!body) return
    pendingBody.value = body
    confirmDialog.value = true
}

/** Confirmación del diálogo: recién aquí se llama al PUT. */
const confirmSave = () => {
    confirmDialog.value = false
    const body = pendingBody.value
    const fetch = async () => await callToFetch(putQuestionsByIdService(id_pregunta.value, body))
    const success = (res) => {
        router.push('/management/questions')
        alertsStore.setAlert({
            type: 'success',
            text: 'Pregunta modificada exitosamente',
        })
    }
    const failed = (err) => {
        alertsStore.setAlert({
            type: 'failed',
            text: 'Error al modificar la pregunta',
        })
        throw new Error('ERROR: No se han podido guardar pregunta:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Preguntas', 'Detalle de pregunta']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row justify="space-between">
                    <v-col sm="12" class="ma-0">
                        <v-form>
                            <TextsTitleSection>Registro de preguntas</TextsTitleSection>
                            <TextsTextSection class="mt-5 ma-0"
                                >Detalle de preguntas de formulario.
                                <div v-if="Object.keys(questionData).length">
                                    <v-row class="mt-5">
                                        <v-col cols="12">
                                            <v-text-field
                                                :model-value="questionData.id_pregunta"
                                                label="Id pregunta"
                                                variant="outlined"
                                                color="c_primary"
                                                readonly
                                            ></v-text-field>
                                        </v-col>
                                    </v-row>
                                    <v-row class="mt-5">
                                        <v-col cols="12">
                                            <v-text-field
                                                :model-value="
                                                    questionData.fecha_actualizacion?.format('DD-MM-YYYY HH:mm') || '--'
                                                "
                                                label="Fecha última actualización"
                                                variant="outlined"
                                                color="c_primary"
                                                readonly
                                            ></v-text-field>
                                        </v-col>
                                    </v-row>

                                    <v-row class="mt-5">
                                        <v-col cols="12">
                                            <v-text-field
                                                v-model="questionData.pregunta"
                                                label="Pregunta"
                                                variant="outlined"
                                                color="c_primary"
                                                persistent-placeholder
                                                :counter="MAX_PREGUNTA"
                                            ></v-text-field>
                                        </v-col>
                                    </v-row>
                                    <v-row class="mt-2">
                                        <v-col cols="12">
                                            <v-textarea
                                                v-model="questionData.tooltip_descripcion"
                                                label="Tooltip descripción"
                                                variant="outlined"
                                                color="c_primary"
                                                auto-grow
                                                persistent-placeholder
                                                :counter="MAX_TOOLTIP"
                                            ></v-textarea>
                                        </v-col>
                                    </v-row>
                                    <v-row class="mt-2">
                                        <v-col cols="12">
                                            <v-textarea
                                                v-model="questionData.descripcion_api"
                                                label="Descripción API"
                                                variant="outlined"
                                                color="c_primary"
                                                auto-grow
                                                persistent-placeholder
                                                :counter="MAX_DESCRIPCION_API"
                                            ></v-textarea>
                                        </v-col>
                                    </v-row>

                                    <TextsTextSection class="font-weight-black">¿Pregunta activa?</TextsTextSection>
                                    <v-radio-group v-model="questionData.activo" inline>
                                        <v-radio
                                            class="font-weight-black"
                                            label="Sí"
                                            :value="true"
                                            :color="'c_primary'"
                                        ></v-radio>
                                        <v-radio
                                            class="font-weight-black"
                                            label="No"
                                            :value="false"
                                            :color="'c_primary'"
                                        ></v-radio>
                                    </v-radio-group>
                                </div>
                                <div class="mt-5 mx-0 px-0" v-if="!Object.keys(questionData).length">
                                    <v-skeleton-loader type="article"></v-skeleton-loader>
                                </div>
                            </TextsTextSection>
                            <v-row justify="end" class="mx-0 mt-4 mb-3" style="display: flex; gap: 16px">
                                <InputsBtnSecondary :icon="'material-symbols:arrow-back'" :event="backPage">
                                    Regresar
                                </InputsBtnSecondary>
                                <InputsBtnPrimary :icon="'material-symbols:save-outline'" :event="saveQuestions">
                                    Guardar
                                </InputsBtnPrimary>
                            </v-row>
                            <ConfirmDeleteDialog
                                v-model="confirmDialog"
                                title="¿Está seguro de querer guardar los cambios?"
                                :detail="`Si se ha seleccionado desactivar esta no aparecerá en formulario. La pregunta que se modificará ${questionData?.id_pregunta ?? ''}.`"
                                :onConfirm="confirmSave"
                                confirmLabel="Guardar"
                            />
                        </v-form>
                    </v-col>
                </v-row>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>

<style lang="scss">
@use './settings';

.v-selection-control .v-label {
    padding-left: 1px;
}

.v-selection-control {
    margin-right: 20px;
}
</style>
