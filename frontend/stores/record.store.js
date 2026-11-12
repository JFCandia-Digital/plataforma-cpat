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

            answersArray.map((obj) => {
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
                    show: alternative.labels == '' ? false : true,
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
            this.record.questions.map((obj) => {
                const active_question = activeQuestions.find((el) => el?.id_pregunta == obj?.id_pregunta)
                if (!!active_question) return (obj.show = true)
                else return (obj.show = false)
            })

            if (!this.record.info.loadForm) {
                const newAnswers = []

                for (let answer of this.record.answers) {
                    const activeQuestion = activeQuestions.find(
                        (obj) => obj?.id_pregunta == answer?.id_pregunta && obj?.indice == answer?.indice
                    )

                    if (!!activeQuestion) newAnswers.push(answer)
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
                if (!accumulator.find((item) => item.id_pregunta === currentObject.id_pregunta)) {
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

const completeRegulatoryQuestions = (answers) => {
    let ArrayKeys = [],
        Array12 = [],
        Array13 = [],
        Array65 = [],
        ArrayAll = [],
        KeysIndice = [],
        UniquesIndice = [],
        maxIndex = 1,
        rutCreador = '',
        fechaCreacion = ''
    for (const a in answers) {
        if (/^12(\d{0,2})$/.test(answers[a].id_pregunta.toString()) && answers[a].indice != 1) {
            Array12.push(answers[a])
            ArrayKeys.push(a)
            maxIndex = answers[a].indice > maxIndex ? answers[a].indice : maxIndex
            KeysIndice.push(answers[a].indice)
        }
        if (/^13(\d{0,2})$/.test(answers[a].id_pregunta.toString()) && answers[a].indice != 1) {
            Array13.push(answers[a])
            ArrayKeys.push(a)
            maxIndex = answers[a].indice > maxIndex ? answers[a].indice : maxIndex
            KeysIndice.push(answers[a].indice)
        }
        if (/^65(\d{0,2})$/.test(answers[a].id_pregunta.toString()) && answers[a].indice != 1) {
            Array65.push(answers[a])
            ArrayKeys.push(a)
            maxIndex = answers[a].indice > maxIndex ? answers[a].indice : maxIndex
            KeysIndice.push(answers[a].indice)
        }
    }
    UniquesIndice = KeysIndice.filter((value, index, self) => self.indexOf(value) === index)

    /** Se buscan fechay  rut en todos los objetos */
    Array12.map((arr) => {
        fechaCreacion = arr.fecha_creacion
        rutCreador = arr.rut_creador
    })
    Array13.map((arr) => {
        fechaCreacion = arr.fecha_creacion
        rutCreador = arr.rut_creador
    })
    Array65.map((arr) => {
        fechaCreacion = arr.fecha_creacion
        rutCreador = arr.rut_creador
    })

    /** Se completan preguntas en blanco para marco normativo (12,13,65) */
    for (let index = 2; index <= maxIndex; index++) {
        /** Se completan las preguntas 12 faltantes */
        let metadata12 = { id_alternativas_escogidas: [], texto_libre: '' }
        let objecto12 = Array12.filter((element) => element.indice == index)

        if (objecto12.length > 0) {
            metadata12 = {
                id_alternativas_escogidas: objecto12[0].metadata.id_alternativas_escogidas,
                texto_libre: objecto12[0].metadata.texto_libre,
            }
        }

        if (UniquesIndice.includes(index)) {
            ArrayAll.push({
                id_pregunta: objecto12.length > 0 ? objecto12[0].id_pregunta : Number.parseInt(`12${index}`),
                metadata: metadata12,
                indice: objecto12.length > 0 ? objecto12[0].indice : index,
                rut_creador: objecto12.length > 0 ? objecto12[0].rut_creador : rutCreador,
                fecha_creacion: objecto12.length > 0 ? objecto12[0].fecha_creacion : fechaCreacion,
            })
        }
        /** Se completan las preguntas 13 faltantes */
        let metadata13 = { id_alternativas_escogidas: [], texto_libre: '' }
        let objecto13 = Array13.filter((element) => element.indice == index)

        if (objecto13.length > 0) {
            metadata13 = {
                id_alternativas_escogidas: objecto13[0].metadata.id_alternativas_escogidas,
                texto_libre: objecto13[0].metadata.texto_libre,
            }
        }

        if (UniquesIndice.includes(index)) {
            ArrayAll.push({
                id_pregunta: objecto13.length > 0 ? objecto13[0].id_pregunta : Number.parseInt(`13${index}`),
                metadata: metadata13,
                indice: objecto13.length > 0 ? objecto13[0].indice : index,
                rut_creador: objecto13.length > 0 ? objecto13[0].rut_creador : rutCreador,
                fecha_creacion: objecto13.length > 0 ? objecto13[0].fecha_creacion : fechaCreacion,
            })
        }

        /** Se completan las preguntas 65 faltantes */
        let metadata65 = { id_alternativas_escogidas: [], texto_libre: '' }
        let objecto65 = Array65.filter((element) => element.indice == index)

        if (objecto65.length > 0) {
            metadata65 = {
                id_alternativas_escogidas: objecto65[0].metadata.id_alternativas_escogidas,
                texto_libre: objecto65[0].metadata.texto_libre,
            }
        }

        if (UniquesIndice.includes(index)) {
            ArrayAll.push({
                id_pregunta: objecto65.length > 0 ? objecto65[0].id_pregunta : Number.parseInt(`65${index}`),
                metadata: metadata65,
                indice: objecto65.length > 0 ? objecto65[0].indice : index,
                rut_creador: objecto65.length > 0 ? objecto65[0].rut_creador : rutCreador,
                fecha_creacion: objecto65.length > 0 ? objecto65[0].fecha_creacion : fechaCreacion,
            })
        }
    }

    for (const ars in answers) {
        for (const ak in ArrayKeys) {
            if (ArrayKeys[ak] == ars) {
                delete answers[ars]
            }
        }
    }

    for (const aal in ArrayAll) {
        answers.push(ArrayAll[aal])
    }

    return answers
}

const completePaymentQuestions = (answers) => {
    let ArrayKeys = [],
        Array16 = [],
        Array17 = [],
        ArrayAll = [],
        KeysIndice = [],
        UniquesIndice = [],
        maxIndex = 1,
        rutCreador = '',
        fechaCreacion = ''

    for (const a in answers) {
        if (/^16(\d{0,2})$/.test(answers[a].id_pregunta.toString()) && answers[a].indice != 1) {
            Array16.push(answers[a])
            ArrayKeys.push(a)
            maxIndex = answers[a].indice > maxIndex ? answers[a].indice : maxIndex
            KeysIndice.push(answers[a].indice)
        }
        if (/^17(\d{0,2})$/.test(answers[a].id_pregunta.toString()) && answers[a].indice != 1) {
            Array17.push(answers[a])
            ArrayKeys.push(a)
            maxIndex = answers[a].indice > maxIndex ? answers[a].indice : maxIndex
            KeysIndice.push(answers[a].indice)
        }
    }

    UniquesIndice = KeysIndice.filter((value, index, self) => self.indexOf(value) === index)

    /** Se buscan fecha y rut en todos los objetos */
    Array16.map((arr) => {
        fechaCreacion = arr.fecha_creacion
        rutCreador = arr.rut_creador
    })
    Array17.map((arr) => {
        fechaCreacion = arr.fecha_creacion
        rutCreador = arr.rut_creador
    })

    /** Se completan preguntas en blanco para marco normativo (16,17) */
    for (let index = 2; index <= maxIndex; index++) {
        /** Se completan las preguntas 16 faltantes */
        let metadata16 = { id_alternativas_escogidas: [], texto_libre: '' }
        let objecto16 = Array16.filter((element) => element.indice == index)

        if (objecto16.length > 0) {
            metadata16 = {
                id_alternativas_escogidas: objecto16[0].metadata.id_alternativas_escogidas,
                texto_libre: objecto16[0].metadata.texto_libre,
            }
        }

        if (UniquesIndice.includes(index)) {
            ArrayAll.push({
                id_pregunta: objecto16.length > 0 ? objecto16[0].id_pregunta : Number.parseInt(`16${index}`),
                metadata: metadata16,
                indice: objecto16.length > 0 ? objecto16[0].indice : index,
                rut_creador: objecto16.length > 0 ? objecto16[0].rut_creador : Array17[0].rut_creador,
                fecha_creacion: objecto16.length > 0 ? objecto16[0].fecha_creacion : Array17[0].fecha_creacion,
            })
        }

        /** Se completan las preguntas 17 faltantes */
        let metadata17 = { id_alternativas_escogidas: [], texto_libre: '' }
        let objecto17 = Array17.filter((element) => element.indice == index)

        if (objecto17.length > 0) {
            metadata17 = {
                id_alternativas_escogidas: objecto17[0].metadata.id_alternativas_escogidas,
                texto_libre: objecto17[0].metadata.texto_libre,
            }
        }

        if (UniquesIndice.includes(index)) {
            ArrayAll.push({
                id_pregunta: objecto17.length > 0 ? objecto17[0].id_pregunta : Number.parseInt(`17${index}`),
                metadata: metadata17,
                indice: objecto17.length > 0 ? objecto17[0].indice : index,
                rut_creador: objecto17.length > 0 ? objecto17[0].rut_creador : Array16[0].rut_creador,
                fecha_creacion: objecto17.length > 0 ? objecto17[0].fecha_creacion : Array16[0].fecha_creacion,
            })
        }
    }

    for (const ars in answers) {
        for (const ak in ArrayKeys) {
            if (ArrayKeys[ak] == ars) {
                delete answers[ars]
            }
        }
    }

    for (const aal in ArrayAll) {
        answers.push(ArrayAll[aal])
    }

    return answers
}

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
