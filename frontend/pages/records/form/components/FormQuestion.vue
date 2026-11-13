<script setup>
import { Icon } from '@iconify/vue'
import { showByTypeInput } from './utils/showByTypeInput'
import { getLabel } from './utils/getLabel'
import { getAlternatives } from './utils/getAlternatives'
import { useSessionStore } from '~/stores/session.store'
import { getOptionsService } from '~/services/integrations/getOptions.service'
import { replacePathQuestionIntegration } from './utils/replacePathQuestionIntegration'
import { getAnswer } from './utils/getAnswer'
import { setAnswer } from './utils/setAnswer'
import { useRecordStore } from '~/stores/record.store'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import InputsDecimal from '~/components/Inputs/Decimal.vue'
import { ref, nextTick } from 'vue'

const sessionStore = useSessionStore()
const recordStore = useRecordStore()
const emit = defineEmits(['setNivel'])
const forceRenderKey = ref(0)
const enableWatch = ref(true)
const ShowQuestions = ref(true)
const questionLength = ref(0)

const props = defineProps({
    question: { type: Object },
    codeInstitutions: { type: String },
    nivel_digitalizacion: { type: Number },
})

watch(
    () => recordStore.activeQuestions,
    () => {
        if (enableWatch.value) {
            forceRenderKey.value++
        }
    },
    { deep: true }
)

const listQuestion = computed(() => {
    return recordStore.questions
})

/** Begin Fix con preguntas de pago */
watch(listQuestion, (NewlistQuestion) => {
    if (questionLength.value != NewlistQuestion.length) {
        questionLength.value = NewlistQuestion.length
        ShowQuestions.value = false
        setTimeout(() => (ShowQuestions.value = true), 0)
    }
})
/** End Fix con preguntas de pago */

onMounted(() => {
    let nivel = recordStore.data.answers.find((element) => element.id_pregunta == 23)
    if (nivel) {
        if (nivel.metadata) {
            emit('setNivel', nivel.metadata.id_alternativas_escogidas[0])
        }
    }
    questionLength.value = recordStore.questions.length

    // console.log("onMounted FormQuestions Question", props.question);
    // console.log("onMounted FormQuestions Habilitada", props.question.habilitada);
    if (props.question.habilitada == true) {
        if (sessionStore.profile?.profile.profile_id != 1) {
            props.question.habilitada = sessionStore.period?.habilitado
        }
    }
})

const eventAnswer = (name, value) => {
    /** Se captura id de nivel de digitalización para pregunta de tipo de expediente */
    console.log({ name, value })
    if (name == 23) {
        emit('setNivel', value)
    }
    const newAnswer = setAnswer(
        value,
        props.question,
        recordStore.answers,
        sessionStore.user.rut,
        recordStore.alternatives,
        recordStore.info.created_at
    )
    setTimeout(() => recordStore.setAnswer(newAnswer), 150)
}

const [loadingOptions, callToFetchOptions] = useFetchAndLoad()
const integrationLoading = ref(false)
const integrationPath = computed(() => {
    if (props.question.tipo_respuesta_render !== 'select-option-integration') return null

    return replacePathQuestionIntegration(
        props.question,
        recordStore.questions,
        recordStore.answers,
        recordStore.alternatives,
        props.codeInstitutions,
        recordStore.info.id
    )
})

const getOptionsFromIntegration = (path) => {
    if (!path) return
    integrationLoading.value = true
    const fetch = async () =>
        await callToFetchOptions(getOptionsService(sessionStore.profile.oae_id, sessionStore.user.rut, path))
    const success = (res) => {
        if (res.length) {
            const newAlternatives = []
            for (let item of res) {
                newAlternatives.push({
                    carga_hijo: props.question?.alternativas?.length && props.question?.alternativas[0]?.carga_hijo,
                    acciones: {},
                    seccion: props.question.seccion,
                    id_preguntas_hijas:
                        props.question?.alternativas?.length && props.question?.alternativas[0]?.labels == ''
                            ? JSON.parse(props.question?.alternativas[0]?.id_preguntas_hijas)
                            : [],
                    id_pregunta: props.question?.id_pregunta,
                    id_alternativa: item.key,
                    labels: item.value,
                    show: true,
                    origin: 'integration',
                })
            }
            recordStore.setIntegrationAlternatives(newAlternatives)
        } else {
            if (recordStore.alternatives.findIndex((element) => element.id_pregunta === props.question?.id_pregunta) > -1) {
                recordStore.removeAlternativesByIdQuestion(props.question?.id_pregunta)
            }
        }

        integrationLoading.value = false
    }

    const failed = (err) => {
        integrationLoading.value = false
        throw new Error(
            'ERROR: Error al obtener las opciones de integración pregunta id:: ' + props.question.id_pregunta + '::' + err
        )
    }
    useAsync(fetch, success, failed, () => {})
}

const clearIntegrationAnswer = () => {
    const clearAnswer = setAnswer(
        '',
        props.question,
        recordStore.answers,
        sessionStore.user.rut,
        recordStore.alternatives,
        recordStore.info.created_at
    )
    recordStore.setAnswer(clearAnswer)
}

watch(
    integrationPath,
    (newPath, oldPath) => {
        if (props.question.tipo_respuesta_render !== 'select-option-integration') return
        if (newPath === oldPath) return

        const shouldClearAnswer = Boolean(oldPath) && Boolean(newPath) && oldPath !== newPath
        if (shouldClearAnswer) {
            clearIntegrationAnswer()
        }
        recordStore.removeAlternativesByIdQuestion(props.question?.id_pregunta)

        if (!newPath) {
            return
        }
        getOptionsFromIntegration(newPath)
    },
    { immediate: true }
)

const renderTextButton = () => {
    let btnText = ''
    if (props.question.grupo_id == 43) btnText = 'Agregar otro dato, documento y/o expediente'
    if (props.question.grupo_id == 64) btnText = 'Agregar otro registro relacionado'
    if (props.question.grupo_id == 104) btnText = 'Agregar otra institución relacionada'
    if (props.question.grupo_id == 12) btnText = 'Agregar otra fuente normativa'
    if (props.question.grupo_id == 16) btnText = 'Agregar otro tipo de pago'
    if ([61, 102, 103].includes(props.question.id_pregunta)) return [null, '']

    const maxIndex = recordStore.activeQuestions
        .filter((q) => q.id_pregunta.toString().startsWith(props.question.id_pregunta))
        .map((p) => p.indice)
    const indice = props.question.indice === Math.max(...maxIndex) ? 'clonable' : ''

    const isFirsElement = recordStore.activeQuestions.find(
        (obj) => obj.grupo_id == props.question.grupo_id && obj.indice == props.question.indice
    )

    let lastPosition
    for (let i = recordStore.activeQuestions.length - 1; i >= 0; i--) {
        if (
            recordStore.activeQuestions[i].grupo_id == props.question.grupo_id &&
            recordStore.activeQuestions[i].indice == props.question.indice
        ) {
            lastPosition = i
            break
        }
    }

    if (!!isFirsElement && isFirsElement.id_pregunta == props.question.id_pregunta && !!isFirsElement.grupo_id) {
        if (lastPosition != -1 && recordStore.activeQuestions[lastPosition].id_pregunta == props.question.id_pregunta) {
            return [indice, btnText]
        }
    }

    if (!!isFirsElement && isFirsElement.id_pregunta == props.question.id_pregunta && !!isFirsElement.grupo_id) {
        return [null, btnText]
    }
    if (lastPosition != -1 && recordStore.activeQuestions[lastPosition].id_pregunta == props.question.id_pregunta) {
        return [indice, btnText]
    }
    if (!!isFirsElement && !!isFirsElement.grupo_id) {
        return [null, btnText]
    }
    return [null, '']
}

const isGroupQuestionStyle = () => {
    const isFirsElement = recordStore.activeQuestions.find(
        (obj) => obj.grupo_id == props.question.grupo_id && obj.indice == props.question.indice
    )

    let lastPosition
    for (let i = recordStore.activeQuestions.length - 1; i >= 0; i--) {
        if (
            recordStore.activeQuestions[i].grupo_id == props.question.grupo_id &&
            recordStore.activeQuestions[i].indice == props.question.indice
        ) {
            lastPosition = i
            break
        }
    }

    if (!!isFirsElement && isFirsElement.id_pregunta == props.question.id_pregunta && !!isFirsElement.grupo_id) {
        if (lastPosition != -1 && recordStore.activeQuestions[lastPosition].id_pregunta == props.question.id_pregunta) {
            return 'margin-bottom: 10px; padding-top: 15px; border: 1px solid #ccc; border-radius: 10px;'
        }
    }

    if (!!isFirsElement && isFirsElement.id_pregunta == props.question.id_pregunta && !!isFirsElement.grupo_id) {
        return 'padding-top: 15px; border-left: 1px solid #ccc;border-right: 1px solid #ccc;border-top: 1px solid #ccc; border-top-left-radius: 10px; border-top-right-radius: 10px;'
    }
    if (lastPosition != -1 && recordStore.activeQuestions[lastPosition].id_pregunta == props.question.id_pregunta) {
        return 'margin-bottom: 10px; border-left: 1px solid #ccc;border-right: 1px solid #ccc; border-bottom: 1px solid #ccc; border-bottom-left-radius: 10px; border-bottom-right-radius: 10px;'
    }
    if (!!isFirsElement && !!isFirsElement.grupo_id) {
        return 'border-left: 1px solid #ccc;border-right: 1px solid #ccc;'
    }
    return ''
}

const addQuestion = () => {
    let indice =
        Math.max(...recordStore.questions.filter((obj) => obj.grupo_id == props.question.grupo_id).map((obj) => obj.indice)) +
            1 || 2
    const questioBase = recordStore.questions.find((obj) => obj.id_pregunta == props.question.grupo_id && obj.indice == 1)

    if (questioBase.id_pregunta_padre === 11) {
        recordStore.addQuestionDuplicate(12, questioBase.id_pregunta_padre, true, indice)
        recordStore.addQuestionDuplicate(13, questioBase.id_pregunta_padre, true, indice)
        recordStore.addQuestionDuplicate(65, questioBase.id_pregunta_padre, true, indice)
    } else {
        //nueva condicion para la nueva pregunta clonada
        if (questioBase.id_pregunta_padre === 15) {
            recordStore.addQuestionDuplicate(16, questioBase.id_pregunta_padre, true, indice)
            recordStore.addQuestionDuplicate(17, questioBase.id_pregunta_padre, true, indice)
        } else {
            recordStore.addQuestionDuplicate(questioBase.id_pregunta, questioBase.id_pregunta_padre, true, indice)
        }
    }
}

const deleteQuestion = async () => {
    recordStore.enableDelete()
    recordStore.deleteQuestionDuplicate(props.question?.indice, props.question?.grupo_id)
    forceRenderKey.value++
}

const handleFocus = () => {
    enableWatch.value = false
}

const handleBlur = () => {
    enableWatch.value = true
}
</script>

<template>
    <v-row class="mt-0" :style="isGroupQuestionStyle()">
        <v-col :class="props.question?.etiqueta_pregunta?.includes('.') && 'pl-9'">
            <template
                v-if="
                    ([18, 20, 105].includes(props.question?.id_pregunta) && ShowQuestions) ||
                    ![18, 20, 105].includes(props.question?.id_pregunta)
                "
            >
                <template v-if="showByTypeInput['select-option-integration'](props.question)">
                    <InputsSelectIntegration
                        v-show="!integrationLoading"
                        :name="props.question?.id_pregunta.toString()"
                        :columnName="'labels'"
                        :columnValue="'labels'"
                        :items="getAlternatives(recordStore.alternatives, props.question, recordStore.alternatives)"
                        :disabled="props.question.habilitada"
                        :label="getLabel(props.question)"
                        :event="eventAnswer"
                        :value="getAnswer(recordStore.answers, props.question, recordStore.alternatives)"
                        :outer-label="true"
                        :hint="props.question.tooltip_descripcion"
                    ></InputsSelectIntegration>
                    <div class="w-100">
                        <v-progress-circular v-show="integrationLoading" indeterminate color="c_primary"></v-progress-circular>
                    </div>
                </template>
                <template v-if="showByTypeInput['text'](props.question)">
                    <InputsText
                        :key="forceRenderKey"
                        :name="props.question?.id_pregunta.toString()"
                        :label="getLabel(props.question)"
                        :event="eventAnswer"
                        :value="getAnswer(recordStore.answers, props.question, recordStore.alternatives)"
                        :disabled="props.question.habilitada"
                        :hint="props.question.tooltip_descripcion"
                        :outer-label="true"
                        @focus="handleFocus"
                        @blur="handleBlur"
                    >
                    </InputsText>
                </template>
                <template v-if="showByTypeInput['select-option'](props.question)">
                    <InputsAutocomplete
                        :key="forceRenderKey"
                        :name="props.question.id_pregunta.toString()"
                        :columnName="'labels'"
                        :columnValue="'labels'"
                        :items="getAlternatives(recordStore.alternatives, props.question, recordStore.alternatives)"
                        :disabled="props.question.habilitada"
                        :label="getLabel(props.question)"
                        :event="eventAnswer"
                        :value="getAnswer(recordStore.answers, props.question, recordStore.alternatives)"
                        :outer-label="true"
                        :hint="props.question.tooltip_descripcion"
                    ></InputsAutocomplete>
                </template>
                <template v-if="showByTypeInput['select-option-no-search'](props.question)">
                    <InputsSelect
                        :name="props.question.id_pregunta.toString()"
                        :columnName="'labels'"
                        :columnValue="'labels'"
                        :items="getAlternatives(recordStore.alternatives, props.question, recordStore.alternatives)"
                        :disabled="props.question.habilitada"
                        :label="getLabel(props.question)"
                        :event="eventAnswer"
                        :value="getAnswer(recordStore.answers, props.question, recordStore.alternatives)"
                        :outer-label="true"
                        :hint="props.question.tooltip_descripcion"
                    ></InputsSelect>
                </template>
                <template v-if="showByTypeInput['multiple-options'](props.question)">
                    <InputsMultipleOption
                        :name="props.question.id_pregunta.toString()"
                        :columnName="'labels'"
                        :columnValue="'id_alternativa'"
                        :items="getAlternatives(recordStore.alternatives, props.question, recordStore.alternatives)"
                        :disabled="props.question.habilitada"
                        :label="getLabel(props.question)"
                        :event="eventAnswer"
                        :value="getAnswer(recordStore.answers, props.question, recordStore.alternatives)"
                        :outer-label="true"
                        :hint="props.question.tooltip_descripcion"
                    ></InputsMultipleOption>
                </template>
                <template v-if="showByTypeInput['validacion-nombre'](props.question)">
                    <InputsTextNotOnlyNumber
                        :name="props.question.id_pregunta.toString()"
                        :label="getLabel(props.question)"
                        :event="eventAnswer"
                        :value="getAnswer(recordStore.answers, props.question, recordStore.alternatives)"
                        :disabled="props.question.habilitada"
                        :outer-label="true"
                        :hint="props.question.tooltip_descripcion"
                    >
                    </InputsTextNotOnlyNumber>
                </template>
                <template v-if="showByTypeInput['date'](props.question)">
                    <InputsMonth
                        :name="props.question.id_pregunta.toString()"
                        :label="getLabel(props.question)"
                        :event="eventAnswer"
                        :value="getAnswer(recordStore.answers, props.question, recordStore.alternatives)"
                        :disabled="props.question.habilitada"
                    ></InputsMonth>
                </template>
                <template v-if="showByTypeInput['number'](props.question)">
                    <InputsNumber
                        :name="props.question.id_pregunta.toString()"
                        :label="getLabel(props.question)"
                        :event="eventAnswer"
                        :value="getAnswer(recordStore.answers, props.question, recordStore.alternatives)"
                        :disabled="props.question.habilitada"
                        :outer-label="true"
                        :hint="props.question.tooltip_descripcion"
                    >
                    </InputsNumber>
                </template>
                <template v-if="showByTypeInput['decimal'](props.question)">
                    <InputsDecimal
                        :name="props.question.id_pregunta.toString()"
                        :label="getLabel(props.question)"
                        :event="eventAnswer"
                        :value="getAnswer(recordStore.answers, props.question, recordStore.alternatives)"
                        :disabled="props.question.habilitada"
                        :outer-label="true"
                        :hint="props.question.tooltip_descripcion"
                    >
                    </InputsDecimal>
                </template>
                <template v-if="showByTypeInput['validacion-url'](props.question)">
                    <InputsUrl
                        :name="props.question.id_pregunta.toString()"
                        :label="getLabel(props.question)"
                        :event="eventAnswer"
                        :value="getAnswer(recordStore.answers, props.question, recordStore.alternatives)"
                        :disabled="props.question.habilitada"
                        :outer-label="true"
                        :hint="props.question.tooltip_descripcion"
                    >
                    </InputsUrl>
                </template>
                <template v-if="showByTypeInput['text-area'](props.question)">
                    <InputsTextarea
                        :name="props.question.id_pregunta.toString()"
                        :label="getLabel(props.question)"
                        :event="eventAnswer"
                        :value="getAnswer(recordStore.answers, props.question, recordStore.alternatives)"
                        :disabled="props.question.habilitada"
                        :hint="props.question.tooltip_descripcion"
                    ></InputsTextarea>
                </template>
                <template v-if="showByTypeInput['radio-button'](props.question)">
                    <InputsRadioButton
                        class="radio_question"
                        :name="props.question.id_pregunta.toString()"
                        :label="getLabel(props.question)"
                        :event="eventAnswer"
                        :value="getAnswer(recordStore.answers, props.question, recordStore.alternatives)"
                        :disabled="props.question.habilitada"
                        :columnName="'labels'"
                        :columnValue="'id_alternativa'"
                        :items="getAlternatives(recordStore.alternatives, props.question, recordStore.alternatives)"
                        :hint="props.question.tooltip_descripcion"
                        :outer-label="true"
                        :digitalizacion="props.nivel_digitalizacion"
                    ></InputsRadioButton>
                </template>
                <template v-if="showByTypeInput['radio-button-card'](props.question)">
                    <InputsRadioButtonCard
                        class="radio_question_card"
                        :name="props.question.id_pregunta.toString()"
                        :label="getLabel(props.question)"
                        :event="eventAnswer"
                        :value="getAnswer(recordStore.answers, props.question, recordStore.alternatives)"
                        :disabled="props.question.habilitada"
                        :columnName="'labels'"
                        :columnValue="'id_alternativa'"
                        :columnDesc="'descripcion'"
                        :items="getAlternatives(recordStore.alternatives, props.question, recordStore.alternatives)"
                        :hint="props.question.tooltip_descripcion"
                        :outer-label="true"
                    ></InputsRadioButtonCard>
                </template>
            </template>
            <InputsBtnTerciary
                v-show="!integrationLoading && renderTextButton()[0] == 'clonable' && props.question.habilitada"
                class="mx-0 mt-1 px-0"
                :icon="'gridicons:add-outline'"
                :event="addQuestion"
                :loading="false"
                :disabled="false"
            >
                {{ renderTextButton(props.question?.etiqueta_pregunta)[1] }}
            </InputsBtnTerciary>

            <InputsBtnTerciary
                v-show="
                    !integrationLoading &&
                    renderTextButton()[0] == 'clonable' &&
                    props.question.habilitada &&
                    props.question?.indice !== 1
                "
                class="ml-4 mt-1 px-0"
                :icon="'mdi:clear-circle-outline'"
                :event="deleteQuestion"
                :loading="false"
                :disabled="false"
            >
                Eliminar pregunta
            </InputsBtnTerciary>
        </v-col>
    </v-row>
</template>

<style lang="scss">
@use './settings';

.v-selection-control--disabled {
    opacity: 0.7;
}

.radio_question {
    .v-selection-control {
        width: 30%;
    }
}

.v-radio-group > .v-input__control > .v-label {
    margin-inline-start: 0px;
}

@media (max-width: 1100px) {
    .radio_question {
        .v-selection-control {
            width: 48%;
        }
    }
}

@media (max-width: 900px) {
    .radio_question {
        .v-selection-control {
            width: 90%;
        }
    }
}
</style>
