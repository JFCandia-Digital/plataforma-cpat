import { defineStore } from 'pinia'

const initial_state = {
    info: {
        id: null,
        code: '--',
        type_record: '',
        type_record_label: '',
        state: '',
        temp_code: '--',
        update_at: '--/--/----',
        created_at: '--/--/----',
        new_record: false,
        edit_type_record: true,
        loadForm: false,
    },
    animate_section: false,
    answers_unsaved: false,
    current_section: null,
    loadSection: false,
    schema: [],
    sections: [],
    questions: [],
    active_questions: [],
    alternatives: [],
    answers: [],
}

export const useRecordStore = defineStore('record', {
    state: () => ({
        record: initial_state,
    }),
    actions: {
        loadRecord() {
            const record = process.client && JSON.parse(window.localStorage.getItem('record'))
            this.record = !record || record == 'undefined' ? initial_state : record
        },

        setRecord(newRecord) {
            this.record = newRecord != null && newRecord != 'undefined' ? newRecord : initial_state
            this.saveRecord()
        },
        removeRecord() {
            this.record = initial_state
            this.saveRecord()
        },
        setInfo(newInfo) {
            this.record = { ...this.record, info: newInfo }
            this.saveRecord()
        },
        saveAnswers() {
            this.record = { ...this.record, answers_unsaved: false }
            this.saveRecord()
        },
        setAnimateSection(state) {
            this.record = { ...this.record, animate_section: state }
            this.saveRecord()
        },
        setSchema(newSchema) {
            this.record = { ...this.record, schema: newSchema }
            this.saveRecord()
        },
        setSections(newSections) {
            this.record = { ...this.record, sections: newSections }
            this.saveRecord()
        },
        setUpdateSection(newValue) {
            this.record = { ...this.record, loadSection: newValue }
            this.saveRecord()
        },
        setCurrentSection(newSection) {
            this.record = { ...this.record, current_section: newSection }
            this.saveRecord()
        },
        setQuestions(newQuestions) {
            this.record = { ...this.record, questions: newQuestions }
            this.saveRecord()
        },
        setAlternatives(newAlternatives) {
            const proccessAlternatives = processesAlternatives({
                ...this.record,
                alternatives: newAlternatives,
            })
            this.record = { ...this.record, alternatives: proccessAlternatives }
            this.saveRecord()
        },
        setIntegrationAlternatives(newAlternatives) {
            const oldAlternatives = this.record.alternatives.filter(
                (obj) => obj.id_pregunta != newAlternatives[0].id_pregunta || obj.origin == 'default'
            )
            oldAlternatives.push(...newAlternatives)
            this.record = { ...this.record, alternatives: oldAlternatives }
            this.saveRecord()
        },
        generateInitialQuestionsDuplicate() {
            const answers = this.record.answers
            const keys = Object.keys(answers)
            /** Se completan preguntas clonables de marco normativo y pago */
            completePaymentQuestions(answers)
            completeRegulatoryQuestions(answers)
            const clonedAnswers = { ...answers }

            // Convertir el objeto en un array de nuevo para reinsertar los elementos en el lugar deseado
            const answersArray = Object.values(clonedAnswers)

            answersArray.forEach((obj) => {
                const largo = (obj.indice + '').length
                const exist = this.record.questions.find((el) => el.id_pregunta == obj.id_pregunta && el.indice == obj.indice)
                const questionBase = this.record.questions.find(
                    (el) => el.id_pregunta == Number.parseInt((obj.id_pregunta + '').slice(0, -largo))
                )

                if (obj.indice && obj.indice != 1 && !exist && questionBase.clonable) {
                    const question = this.record.questions.find(
                        (el) => Number.parseInt((obj.id_pregunta + '').slice(0, -largo)) == el.id_pregunta
                    )
                    this.addQuestionDuplicate(question?.id_pregunta, question?.id_pregunta_padre, true, obj.indice)
                }
            })
            this.record.answers = answersArray
        },
        addQuestionDuplicate(id_pregunta, idPreguntaPadre, isDeleteable, indice) {
            if (!id_pregunta) return
            const index = this.record.questions.findIndex((obj) => obj.id_pregunta == id_pregunta)
            const question = this.record.questions[index]
            let newQuestion = {
                ...question,
                id_pregunta: Number.parseInt(String(question?.id_pregunta_base) + indice),
                etiqueta_pregunta: question?.etiqueta_pregunta + '-' + indice,
                id_pregunta_padre: idPreguntaPadre,
                multiple: false,
                deleteable: isDeleteable,
                clonable: false,
                indice: indice,
                id_alternativa_selected: null,
            }

            const newAlternatives = []
            let idPreguntasHijas = []
            if (newQuestion?.alternativas?.length) {
                for (let alternative of newQuestion?.alternativas) {
                    idPreguntasHijas = [...idPreguntasHijas, JSON.parse(alternative.id_preguntas_hijas)]
                    const idPreguntasHijasQuestion = JSON.parse(alternative.id_preguntas_hijas)

                    const newAlternative = {
                        ...alternative,
                        id_alternativa: Number.parseInt(String(alternative?.id_alternativa) + indice),
                        id_alternativa_selected: alternative?.id_alternativa,
                        id_preguntas_hijas: idPreguntasHijasQuestion.length
                            ? JSON.stringify(idPreguntasHijasQuestion.map((obj) => Number.parseInt(String(obj) + indice)))
                            : '[]',
                    }

                    newAlternatives.push(newAlternative)
                }
                if (newAlternatives.length) {
                    newQuestion = { ...newQuestion, alternativas: newAlternatives }
                }
            }

            let lastPosition
            for (let i = this.record.questions.length - 1; i >= 0; i--) {
                if (this.record.questions[i].grupo_id == question.grupo_id) {
                    lastPosition = i
                    break
                }
            }
            if (lastPosition != -1) {
                this.record.questions.splice(lastPosition + 1, 0, newQuestion)
            }
            this.processesActiveQuestions()
            this.setAlternativesQuestionDuplicate(newQuestion, idPreguntasHijas)
            this.saveRecord()
        },
        setAlternativesQuestionDuplicate(newQuestion, preguntas_hijas) {
            if (!newQuestion.alternativas?.length) return
            for (let alternative of newQuestion.alternativas) {
                const newAlternative = {
                    seccion: newQuestion.section,
                    ...alternative,
                    id_pregunta: newQuestion.id_pregunta,
                    origin: 'default',
                    id_preguntas_hijas: JSON.parse(alternative?.id_preguntas_hijas) || [],
                    show: alternative.labels != '',
                }
                this.record.alternatives.push(newAlternative)
            }
            if (!preguntas_hijas.length) return
            for (let pregunta_hija of preguntas_hijas) {
                this.addQuestionDuplicate(pregunta_hija[0], newQuestion.id_pregunta, false, newQuestion?.indice)
            }
        },
        deleteQuestionDuplicate(indice, grupo_id) {
            const questions = this.record.questions.filter((obj) => obj.grupo_id == grupo_id && obj.indice == indice)
            if (questions.length) {
                for (let questionToRemove of questions) {
                    const index = this.record.questions.findIndex((obj) => obj.id_pregunta == questionToRemove?.id_pregunta)
                    if (index != -1) {
                        this.processesActiveQuestions()
                        this.removeAlternativesByIdQuestion(questionToRemove?.id_pregunta)

                        this.record.questions.splice(index, 1)
                        this.processesActiveQuestions()
                    }
                }
                this.saveRecord()
            }
        },
        removeAlternativesByIdQuestion(id_pregunta) {
            const newAlternatives = []
            for (let alternative of this.record.alternatives) {
                if (alternative.id_pregunta != id_pregunta || alternative.origin === 'default') {
                    newAlternatives.push(alternative)
                }
            }
            this.record = { ...this.record, alternatives: newAlternatives }
            this.saveRecord()
        },
        processesActiveQuestions() {
            const activeQuestions = processesActivesQuestionsFn(this.record)
            this.record.questions.forEach((obj) => {
                const active_question = activeQuestions.find((el) => el?.id_pregunta == obj?.id_pregunta)
                obj.show = !!active_question
            })

            if (!this.record.info.loadForm) {
                const newAnswers = []

                for (let answer of this.record.answers) {
                    const activeQuestion = activeQuestions.find(
                        (obj) => obj?.id_pregunta == answer?.id_pregunta && obj?.indice == answer?.indice
                    )

                    if (activeQuestion) newAnswers.push(answer)
                    else continue
                }
                this.record = {
                    ...this.record,
                    active_questions: activeQuestions,
                    answers: newAnswers,
                }
            } else {
                this.record = { ...this.record, active_questions: activeQuestions }
            }
            this.saveRecord()
        },
        setAnswers(newAnswers) {
            const formatNewAnswers = newAnswers.map((obj) => {
                if (!obj.hasOwnProperty('fecha_creacion') && this.record.info.created_at != initial_state.info.created_at) {
                    if (newAnswers.length === 1) {
                        obj.fecha_creacion = customMoment(this.record.info.created_at)
                            .utcOffset('-0300')
                            .format('YYYY-MM-DD HH:mm:ss')
                    } else {
                        obj.fecha_creacion = customMoment(this.record.info.created_at).format('YYYY-MM-DD HH:mm:ss')
                    }
                }

                if (obj.indice) {
                    if (obj.indice != 1) {
                        let [text_split, id_alternativa_split] = obj?.metadata?.texto_libre.split('||')

                        const formatAnswer = {
                            ...obj,
                            id_pregunta: Number.parseInt(obj.id_pregunta + '' + obj.indice),
                            metadata: {
                                texto_libre: text_split,
                                id_alternativas_escogidas: obj?.metadata?.id_alternativas_escogidas,
                            },
                        }
                        return formatAnswer
                    } else {
                        return obj
                    }
                }
            })
            this.record = { ...this.record, answers: formatNewAnswers }
            this.saveRecord()
        },
        setAnswer(newAnswer) {
            const index = this.record.answers.findIndex((obj) => obj?.id_pregunta == newAnswer?.id_pregunta)
            const oldAnswer = index != -1 ? this.record.answers[index] : null

            // ajustar setAnswer; comparar responde anterior vs nueva. Solo marca cambios si hay modificación real.
            if (oldAnswer && !hasAnswerChanged(oldAnswer, newAnswer)) {
                return
            }

            if (index != -1) {
                if (handleRenderException(newAnswer, this.record.answers)) {
                    this.record.answers = [...this.record.answers.filter((item) => item.id_pregunta !== newAnswer?.id_pregunta)]

                    this.record.answers.push(newAnswer)

                    this.record = { ...this.record, answers_unsaved: true }
                    this.saveRecord()
                    return
                } else {
                    this.record.answers = [...this.record.answers.filter((item) => item.id_pregunta !== newAnswer?.id_pregunta)]
                }
            }
            this.record.answers.push(newAnswer)

            //  this.setAnswers([...this.record.answers, newAnswer])
            this.record = { ...this.record, answers_unsaved: true }
            this.saveRecord()

            const proccessAlternatives = processesAlternatives(this.record)

            this.record = {
                ...this.record,
                alternatives: proccessAlternatives,
                info: { ...this.record.info, loadForm: false },
            }
            this.saveRecord()

            this.processesActiveQuestions()
        },
        saveRecord() {
            process.client && window.localStorage.setItem('record', JSON.stringify(this.record))
        },
        enableDelete() {
            const recordInfo = { ...this.record.info, loadForm: false }
            this.setInfo(recordInfo)
            this.record = { ...this.record, answers_unsaved: true }
        },
    },
    getters: {
        data() {
            return this.record
        },

        info() {
            return this.record.info
        },
        answersUnsaved() {
            return this.record.answers_unsaved
        },
        animateSection() {
            return this.record.animate_section
        },
        schema() {
            return this.record.schema
        },
        sections() {
            return this.record.sections
        },
        loadSection() {
            return this.record.loadSection
        },
        currentSection() {
            return this.record.sections.find((obj) => obj.name == this.record.current_section)
        },
        questions() {
            return sortArray(this.record.questions)
        },
        activeQuestions() {
            return sortArray(this.record.active_questions)
        },
        alternatives() {
            return this.record.alternatives
        },
        answers() {
            return this.record.answers
        },
        getPercentAnswered() {
            const relevant = this.record.active_questions.filter((obj) => {
                return !obj.pregunta?.toLowerCase()?.includes('opcional')
            })
            const enabled = relevant.filter((obj) => obj?.habilitada)
            // Sin periodo vigente las preguntas llegan con habilitada=false y el avance salía 0% con el formulario lleno.
            const pool = enabled.length ? enabled : relevant

            const answeredQuestions = this.record.answers.filter((obj) => {
                const meta = obj?.metadata
                const picked = Array.isArray(meta?.id_alternativas_escogidas) ? meta.id_alternativas_escogidas : []
                const isValidQuestion = pool.find((el) => el.id_pregunta == obj?.id_pregunta)
                if (isValidQuestion != undefined) {
                    if (obj.id_pregunta === 28) {
                        const alt = this.record.alternatives.find((item) => item.id_alternativa == picked[0])
                        return picked.length > 0 && meta?.texto_libre != '' && alt?.show
                    } else {
                        return picked.length > 0 || meta?.texto_libre != ''
                    }
                }
            })

            const uniqueAnsweredQuestions = answeredQuestions.reduce((accumulator, currentObject) => {
                if (!accumulator.some((item) => item.id_pregunta === currentObject.id_pregunta)) {
                    accumulator.push(currentObject)
                }
                return accumulator
            }, [])

            const denom = pool.length
            if (!denom) return 0
            return ((uniqueAnsweredQuestions.length / denom) * 100).toFixed(1)
        },
        getQuestionWithoutAnswer() {
            const answeredQuestions = this.record.active_questions.filter((obj) => {
                const isValidQuestion = this.record.answers.find(
                    (el) =>
                        el?.id_pregunta == obj?.id_pregunta &&
                        !obj?.pregunta?.toLowerCase()?.includes('opcional') &&
                        obj?.habilitada
                )
                if (!isValidQuestion) return true
                const picked = Array.isArray(isValidQuestion.metadata?.id_alternativas_escogidas)
                    ? isValidQuestion.metadata.id_alternativas_escogidas
                    : []
                return picked.length == 0 && (isValidQuestion.metadata?.texto_libre || '') == ''
            })

            return answeredQuestions.map((obj) => {
                const question = this.record.questions.find((el) => el.id_pregunta == obj.id_pregunta)
                const formatSeccion = question?.seccion.replaceAll('_', ' ').replace(/\b\w/g, (c) => c.toUpperCase())
                return {
                    valid: !question.pregunta?.toLowerCase()?.includes('opcional') && question?.habilitada,
                    msg: 'Sección: ' + formatSeccion + ' - Pregunta Nª' + question?.etiqueta_pregunta,
                }
            })
        },
    },
})

const sortArray = (array) => {
    const index = array.findIndex((element) => element.etiqueta_pregunta == 24)
    const firstQuestions = array
        .slice(0, index)
        .sort((a, b) => Number.parseFloat(a.etiqueta_pregunta) - Number.parseFloat(b.etiqueta_pregunta) && a.indice - b.indice)

    //Nueva modificacion para ordenar la pregunta 15 y sus clonadas correctamente
    let data = firstQuestions.concat(array.slice(index))
    const pregunta15Index = data.findIndex((item) => item.id_pregunta === 15)
    if (pregunta15Index > 0) {
        const pregunta15Item = data[pregunta15Index]
        const childItems = data.filter((item) => item.id_pregunta_padre === 15)
        const newData = data.filter((item) => item.id_pregunta !== 15 && item.id_pregunta_padre !== 15)
        newData.splice(pregunta15Index, 0, pregunta15Item)
        newData.splice(pregunta15Index + 1, 0, ...childItems)

        return newData
    } else {
        //Return anterior anterior
        return firstQuestions.concat(array.slice(index))
    }
}

const processesAlternatives = ({ alternatives, answers }) => {
    const ids_to_hide = new Set()
    alternatives.forEach((alternative) => {
        if (alternative?.acciones?.show?.alternativas?.length) {
            alternative.acciones.show.alternativas.forEach((id) => {
                ids_to_hide.add(id)
            })
        }
    })

    alternatives.forEach((alternative, index) => {
        if (alternatives[index].labels != '') {
            alternatives[index].show = !Array.from(ids_to_hide).includes(alternative.id_alternativa)
        }
    })

    for (let answer of answers) {
        if (!answer?.metadata?.id_alternativas_escogidas?.length) continue
        for (let id_alternativa_escogida of answer.metadata.id_alternativas_escogidas) {
            const alternative = alternatives.find((obj) => obj.id_alternativa == id_alternativa_escogida)
            if (!alternative?.acciones?.show?.alternativas?.length) continue
            for (let id_alternative_to_show of alternative.acciones.show.alternativas) {
                alternatives = alternatives.map((obj) => {
                    if (obj.id_alternativa != id_alternative_to_show || obj.show) return obj
                    return { ...obj, show: true }
                })
            }
        }
    }

    return alternatives
}

const handleException = (question, answers) => {
    if (question.id_pregunta_base === 86 && question?.indice === 1) {
        const answer = answers.find((obj) => obj?.id_pregunta === 85)
        return !!answer && answer?.metadata.texto_libre === 'No se encuentra certificado'
    }
    if (question.id_pregunta_base === 86 && question?.indice != 1) {
        const answer = answers.find((obj) => obj?.id_pregunta === Number.parseInt(85 + `${question.indice}`))
        return !!answer && answer?.metadata.texto_libre === 'No se encuentra certificado'
    }
    if (question.id_pregunta_base === 90 && question?.indice === 1) {
        const answer = answers.find((obj) => obj?.id_pregunta === 89)
        return !!answer && answer?.metadata.texto_libre === 'No se encuentra certificado'
    }
    if (question.id_pregunta_base === 90 && question?.indice !== 1) {
        const answer = answers.find((obj) => obj?.id_pregunta === Number.parseInt(89 + `${question.indice}`))
        return !!answer && answer?.metadata.texto_libre === 'No se encuentra certificado'
    }
}

//Function agregada para evitar el render visual
const handleRenderException = (answer, answers) => {
    const level = ['Nivel 1', 'Nivel 2', 'Nivel 3']

    if (answer.id_pregunta == 23) {
        const selected = answers.find((item) => item.id_pregunta === 23)
        return level.includes(selected.metadata.texto_libre) && level.includes(answer.metadata.texto_libre)
    }
    return false
}

const sortMetadataIds = (metadata = {}) => {
    const ids = Array.isArray(metadata?.id_alternativas_escogidas) ? [...metadata.id_alternativas_escogidas] : []
    return ids.sort((a, b) => Number(a) - Number(b))
}

const hasAnswerChanged = (oldAnswer, newAnswer) => {
    const oldMetadata = oldAnswer?.metadata || {}
    const newMetadata = newAnswer?.metadata || {}

    if ((oldMetadata?.texto_libre || '') !== (newMetadata?.texto_libre || '')) return true
    if (JSON.stringify(sortMetadataIds(oldMetadata)) !== JSON.stringify(sortMetadataIds(newMetadata))) return true
    if ((oldAnswer?.indice || 1) !== (newAnswer?.indice || 1)) return true

    return false
}

const processesActivesQuestionsFn = ({ questions, alternatives, answers }) => {
    const activeQuestions = []

    for (let question of questions) {
        // Se salta las preguntas que no deben estarpor su etiqueta "0"
        if (question.etiqueta_pregunta == '0') continue

        // Agrega preguntas base
        if (!question.id_pregunta_padre) {
            activeQuestions.push({
                seccion: question?.seccion,
                id_pregunta: question?.id_pregunta,
                indice: question?.indice,
                grupo_id: question?.grupo_id,
                pregunta: question?.pregunta,
                etiqueta_pregunta: question?.etiqueta_pregunta,
                tipo_pregunta_render: question?.tipo_pregunta_render,
                habilitada: question?.habilitada,
            })
            continue
        }

        if (question?.id_pregunta_base === 86 || question?.id_pregunta_base === 90) {
            if (handleException(question, answers)) {
                activeQuestions.push({
                    seccion: question?.seccion,
                    id_pregunta: question?.id_pregunta,
                    indice: question?.indice,
                    grupo_id: question?.grupo_id,
                    pregunta: question?.pregunta,
                    etiqueta_pregunta: question?.etiqueta_pregunta,
                    tipo_pregunta_render: question?.tipo_pregunta_render,
                    habilitada: question?.habilitada,
                })
                continue
            } else {
                continue
            }
        }

        // Se salta las preguntas cuyos padres no han sido respondidas
        const parentAnswer = answers.find((obj) => obj?.id_pregunta == question?.id_pregunta_padre)
        if (!parentAnswer) continue

        // Se salta las preguntas cuyos padres no estan activas
        const parentQuestionActive = activeQuestions.find((obj) => obj.id_pregunta == question.id_pregunta_padre)
        if (!parentQuestionActive) continue

        const parentQuestion = questions.find((obj) => obj.id_pregunta == question.id_pregunta_padre)
        if (!parentQuestion) continue

        // Agrega preguntas en funcion de su alternativa padre respondida como "texto"
        if (typeInput[parentQuestion.tipo_respuesta_render] == 'text') {
            // Se salta preguntas tipo "texto" que no tengan una respuesta valida
            if (parentAnswer.metadata?.texto_libre == '' || parentAnswer.metadata?.texto_libre == null) continue

            // Agrega preguntas tipo "texto" que tengan una respuesta valida
            if (parentAnswer.metadata?.texto_libre != '' && parentAnswer.metadata?.texto_libre != null) {
                activeQuestions.push({
                    seccion: question?.seccion,
                    id_pregunta: question?.id_pregunta,
                    indice: question?.indice,
                    grupo_id: question?.grupo_id,
                    pregunta: question?.pregunta,
                    etiqueta_pregunta: question?.etiqueta_pregunta,
                    tipo_respuesta_render: question?.tipo_respuesta_render,
                    habilitada: question?.habilitada,
                })
                continue
            }
        }

        const baseClonable = questions.find((obj) => obj.id_pregunta == question.id_pregunta_base)?.clonable

        // Agrega preguntas en funcion de su alternativa padre respondida como "alternativa"
        if (typeInput[parentQuestion.tipo_respuesta_render] == 'alternative') {
            if (searchQuestionOfAlternative(parentAnswer.metadata, question, alternatives, baseClonable)) {
                activeQuestions.push({
                    seccion: question?.seccion,
                    id_pregunta: question?.id_pregunta,
                    indice: question?.indice,
                    grupo_id: question?.grupo_id,
                    pregunta: question?.pregunta,
                    etiqueta_pregunta: question?.etiqueta_pregunta,
                    tipo_pregunta_render: question?.tipo_pregunta_render,
                    habilitada: question?.habilitada,
                })
                continue
            }

            // Se salta preguntas tipo "alternativa" que no tengan una respuesta valida
            if (!searchQuestionOfAlternative(parentAnswer.metadata, question, alternatives, baseClonable)) continue
        }
    }

    return activeQuestions
}

const searchQuestionOfAlternative = (
    { id_alternativas_escogidas },
    { id_pregunta, id_pregunta_base, indice },
    alternatives,
    baseClonable
) => {
    for (let alternativa_escogida of id_alternativas_escogidas) {
        const alternative = alternatives.find((obj) => obj.id_alternativa == alternativa_escogida)
        if (indice == 1) {
            for (let pregunta_hija of alternative.id_preguntas_hijas) {
                if (pregunta_hija == id_pregunta) return true
                continue
            }
        } else if (indice != 1 && baseClonable) {
            for (let pregunta_hija of alternative.id_preguntas_hijas) {
                if (pregunta_hija == id_pregunta_base) return true
                continue
            }
        } else if (indice != 1) {
            for (let pregunta_hija of alternative.id_preguntas_hijas) {
                if (pregunta_hija == id_pregunta) return true
                if (pregunta_hija == id_pregunta_base) return true
                continue
            }
        }
    }
}

/**
 * Agrupa por prefijo las respuestas de preguntas clonadas (indice distinto de 1) cuyo id es
 * el prefijo seguido de hasta dos dígitos, p. ej. 12, 123 o 1210 para el prefijo 12.
 */
const collectClonedAnswers = (answers, prefixes) => {
    const groups = Object.fromEntries(prefixes.map((prefix) => [prefix, []]))
    const keys = []
    const indices = []
    let maxIndex = 1
    for (const key in answers) {
        const answer = answers[key]
        const id = answer.id_pregunta.toString()
        for (const prefix of prefixes) {
            if (new RegExp(String.raw`^${prefix}(\d{0,2})$`).test(id) && answer.indice != 1) {
                groups[prefix].push(answer)
                keys.push(key)
                maxIndex = Math.max(maxIndex, Number(answer.indice) || 0)
                indices.push(answer.indice)
            }
        }
    }
    const uniqueIndices = indices.filter((value, index, self) => self.indexOf(value) === index)
    return { groups, keys, uniqueIndices, maxIndex }
}

/** Copia la respuesta existente para ese índice o crea una en blanco con el rut y fecha de respaldo. */
const buildClonedAnswer = (prefix, index, group, getFallback) => {
    const existing = group.find((element) => element.indice == index)
    if (existing) {
        return {
            id_pregunta: existing.id_pregunta,
            metadata: {
                id_alternativas_escogidas: existing.metadata.id_alternativas_escogidas,
                texto_libre: existing.metadata.texto_libre,
            },
            indice: existing.indice,
            rut_creador: existing.rut_creador,
            fecha_creacion: existing.fecha_creacion,
        }
    }
    const fallback = getFallback(prefix)
    return {
        id_pregunta: Number.parseInt(`${prefix}${index}`),
        metadata: { id_alternativas_escogidas: [], texto_libre: '' },
        indice: index,
        rut_creador: fallback.rut_creador,
        fecha_creacion: fallback.fecha_creacion,
    }
}

/**
 * Completa en blanco las preguntas clonables que faltan en cada índice usado por el grupo,
 * reemplazando las respuestas originales por la lista completa (al final de answers).
 * getFallback(prefix, groups) entrega el rut_creador y la fecha_creacion de las que se crean.
 */
const completeClonableQuestions = (answers, prefixes, getFallback) => {
    const { groups, keys, uniqueIndices, maxIndex } = collectClonedAnswers(answers, prefixes)
    const completed = []
    for (let index = 2; index <= maxIndex; index++) {
        if (!uniqueIndices.includes(index)) continue
        for (const prefix of prefixes) {
            completed.push(buildClonedAnswer(prefix, index, groups[prefix], (p) => getFallback(p, groups)))
        }
    }

    for (const key of keys) {
        delete answers[key]
    }
    answers.push(...completed)
    return answers
}

/** Marco normativo (12, 13, 65): las preguntas nuevas usan el rut y fecha de la última respuesta encontrada. */
const completeRegulatoryQuestions = (answers) =>
    completeClonableQuestions(answers, [12, 13, 65], (_prefix, groups) => {
        const last = [...groups[12], ...groups[13], ...groups[65]].at(-1)
        return last
            ? { rut_creador: last.rut_creador, fecha_creacion: last.fecha_creacion }
            : { rut_creador: '', fecha_creacion: '' }
    })

/** Pagos (16, 17): una pregunta nueva toma el rut y fecha de la primera respuesta de la otra pregunta del par. */
const completePaymentQuestions = (answers) =>
    completeClonableQuestions(answers, [16, 17], (prefix, groups) => (prefix === 16 ? groups[17][0] : groups[16][0]))

const typeInput = {
    'select-option': 'alternative',
    'select-option-integration': 'alternative',
    'select-option-no-search': 'alternative',
    text: 'text',
    number: 'text',
    decimal: 'text',
    date: 'text',
    'text-area': 'text',
    'radio-button': 'alternative',
    'radio-button-card': 'alternative',
    'multiple-options': 'alternative',
}
