<script setup>
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { getRecordGeneralSchemaService } from '~/services/records/getRecordGeneralSchema.service'
import { getRecordSchemaAdapter } from '~/adapters/records/getRecordSchema.adapter'
import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()

const props = defineProps({
    formData: { type: Object },
    setDisabledQuestions: { type: Function },
    setTotalQuestions: { type: Function },
})

const selectedSections = ref([])
const selectedQuestions = ref([])
const allEnabledQuestions = ref(!props.formData.preguntas_deshabilitadas.length)
const questionsDialog = ref(false)

const showQuestionsDialog = () => {
    questionsDialog.value = true
}

const setSelectedQuestions = () => {
    allEnabledQuestions.value = selectedQuestions.value.length == recordSchemaData.value.length
    setTimeout(() => {
        props.setDisabledQuestions(
            recordSchemaData.value.questions
                .filter((obj) => !selectedQuestions.value.includes(obj.id_pregunta))
                .map((obj) => obj.id_pregunta)
        )
    }, 200)
}

const setAllEnabledQuestions = () => {
    if (allEnabledQuestions.value) {
        selectedQuestions.value = []
        props.setDisabledQuestions(recordSchemaData.value.questions.map((obj) => obj.id_pregunta))
    } else {
        selectedQuestions.value = recordSchemaData.value.questions.map((obj) => obj.id_pregunta)
        props.setDisabledQuestions([])
    }
}

onMounted(() => {
    getRecordSchema()
})

const recordSchemaData = ref({})
const [loadingRecordSchema, callToFetchRecordSchema] = useFetchAndLoad()
const getRecordSchema = () => {
    const fetch = async () =>
        await callToFetchRecordSchema(getRecordGeneralSchemaService(sessionStore.profile.oae_id, sessionStore.user.rut))
    const success = (res) => {
        const schema = getRecordSchemaAdapter(res.preguntas)
        recordSchemaData.value = {
            sections: schema[0],
            questions: schema[1].filter((obj) => obj.etiqueta_pregunta),
        }
        selectedSections.value = schema[0].map((obj) => obj.label)
        props.setTotalQuestions?.(recordSchemaData.value.questions.length)
        if (allEnabledQuestions.value) {
            selectedQuestions.value = schema[1].map((obj) => obj.id_pregunta)
        } else {
            selectedQuestions.value = recordSchemaData.value.questions
                .filter((obj) => !props.formData.preguntas_deshabilitadas.includes(obj.id_pregunta))
                .map((obj) => obj.id_pregunta)
        }
    }
    const failed = (err) => {
        throw new Error('No se ha podido obtener la estructura del formulario:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <div v-show="!Object.keys(recordSchemaData)?.length" class="inline-flex items-center mt-4">
        <v-progress-circular indeterminate color="c_primary"></v-progress-circular>
        <small class="ml-3">Cargando preguntas de caracterización...</small>
    </div>
    <v-row v-show="Object.keys(recordSchemaData).length" justify="space-between" class="seleccion border rounded mx-0 my-2">
        <v-col cols="auto">
            <v-checkbox v-model="allEnabledQuestions" @click="setAllEnabledQuestions" hide-details color="c_primary">
                <template v-slot:label>
                    <div class="flex">
                        <p>Todas las preguntas seleccionadas</p>
                        <small
                            >{{
                                recordSchemaData?.questions?.length - props.formData?.preguntas_deshabilitadas?.length
                            }}
                            preguntas seleccionadas para el periodo</small
                        >
                    </div>
                </template>
            </v-checkbox>
        </v-col>
        <v-col cols="auto" class="inline-flex items-center">
            <v-dialog v-model="questionsDialog" width="700">
                <template v-slot:activator="{ props }">
                    <InputsBtnPrimary
                        :icon="'mdi:pencil-outline'"
                        :loading="questionsDialog"
                        :disabled="questionsDialog"
                        :event="showQuestionsDialog"
                    >
                        Editar selección
                    </InputsBtnPrimary>
                </template>
                <v-card class="py-2 text-text">
                    <v-card-text :style="'font-size: 18px !important; font-weight: 500;'"> Selección de preguntas </v-card-text>
                    <v-divider></v-divider>
                    <div class="ma-6">
                        <v-checkbox
                            class="general-checkbox"
                            v-model="allEnabledQuestions"
                            @click="setAllEnabledQuestions"
                            hide-details
                            density="compact"
                            color="c_primary"
                        >
                            <template v-slot:label>
                                <div class="flex">
                                    <p>
                                        Selección de preguntas
                                        {{
                                            recordSchemaData?.questions?.length - props.formData?.preguntas_deshabilitadas?.length
                                        }}
                                    </p>
                                </div>
                            </template>
                        </v-checkbox>
                        <v-card-text class="pa-0 mt-2 mb-6" :style="'font-size: 14px !important; font-weight: 700;'">
                            Categorias de preguntas
                        </v-card-text>
                        <InputsMultipleSelect
                            :name="'responsable'"
                            :columnName="'label'"
                            :columnValue="'label'"
                            :items="recordSchemaData.sections"
                            :label="'Secciones'"
                            :event="() => {}"
                            v-model="selectedSections"
                            :labelBold="false"
                        ></InputsMultipleSelect>
                        <div class="body-dialog">
                            <template v-for="(item, index) of selectedSections" :key="index">
                                <TextsSubtitleSection>{{ item }}</TextsSubtitleSection>
                                <div
                                    v-for="(question, indexQuestion) of recordSchemaData.questions.filter(
                                        (obj) => obj.seccion == recordSchemaData.sections.find((el) => el.label == item).name
                                    )"
                                    :key="indexQuestion"
                                    class="inline-flex flex-wrap"
                                >
                                    <v-checkbox
                                        class="question-checkbox mr-6 py-0"
                                        v-model="selectedQuestions"
                                        hide-details
                                        density="compact"
                                        color="c_primary"
                                        @click="setSelectedQuestions"
                                        :value="question.id_pregunta"
                                    >
                                        <template v-slot:label>
                                            <div class="flex">
                                                <p>{{ question.pregunta }}</p>
                                            </div>
                                        </template>
                                    </v-checkbox>
                                </div>
                                <div class="mb-3"></div>
                            </template>
                        </div>
                    </div>
                    <v-card-actions>
                        <v-spacer></v-spacer>
                        <InputsBtnSecondary class="px-4" :event="() => (questionsDialog = false)"> Cancelar </InputsBtnSecondary>
                        <InputsBtnPrimary class="px-4" :event="() => (questionsDialog = false)"> Guardar </InputsBtnPrimary>
                    </v-card-actions>
                </v-card>
            </v-dialog>
        </v-col>
    </v-row>
</template>

<style lang="scss">
@use './settings';

.seleccion {
    border-color: #aaa !important;
}

.seleccion .v-label {
    opacity: 1;
}

.seleccion p {
    font-size: 18px;
    font-weight: 500;
    color: #373737;
}

.seleccion small {
    font-size: 14;
    color: #373737;
}

.general-checkbox p {
    font-size: 14px;
    font-weight: 700;
    color: #373737;
}

.general-checkbox .v-label {
    opacity: 1;
}

.general-checkbox .v-selection-control__input {
    justify-content: left;
}

.question-checkbox p {
    font-size: 14px;
    font-weight: 400;
    color: #373737;
}

.question-checkbox .v-label {
    opacity: 1;
}

.body-dialog::-webkit-scrollbar {
    background-color: transparent !important;
    width: 6px !important;
}

.body-dialog::-webkit-scrollbar-thumb {
    background-color: #999 !important;
    border-radius: 5px;
}

.body-dialog {
    margin: 0 10px 10px;
    max-height: 400px;
    overflow-y: scroll;
    overflow-x: hidden;
}
</style>
