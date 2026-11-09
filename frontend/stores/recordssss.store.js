import { defineStore } from 'pinia'

const initial_State = {
    current_section: null,
    animate_section: false,
    answers_unsaved: false,
    info: {
        code: '--',
        temp_code: '--',
        update_at: '--/--/----',
        new_record: false,
        loading: false,
    },
    sections: [],
    questions: [],
    questions_actives: [],
    alternatives: [],
    answers: [],
    data: null,
}

export const useRecordStore = defineStore('record', {
    state: () => ({
        record: initial_State,
    }),
    actions: {
        loadRecord() {
            const record = process.client && JSON.parse(window.localStorage.getItem('record'))
            if (!record || record == 'undefined') this.record = initial_State
            else this.record = record
        },
        setRecord(newRecord) {
            this.record = newRecord != null && newRecord != 'undefined' ? newRecord : initial_State
            this.saveLocalStorage()
        },
        removeRecord() {
            this.record = initial_State
            this.saveLocalStorage()
        },
        setInfo(newInfo) {
            this.record = { ...this.record, info: newInfo }
            this.saveLocalStorage()
        },
        setAnimateSection(state) {
            this.record = { ...this.record, animate_section: state }
            this.saveLocalStorage()
        },
        setRecordSchema(data) {
            const [sections, questions, alternatives] = getRecordStructure(data)
            const questions_actives = getQuestionsActive(this.record, questions, alternatives)
            this.record = {
                ...this.record,
                data,
                sections,
                questions,
                questions_actives,
                alternatives,
            }
            this.setShowAllAlternative()
            this.saveLocalStorage()
        },
        setCurrentSection(newSection) {
            this.record = { ...this.record, current_section: newSection }
            this.saveLocalStorage()
        },
        setInitialAnswers(newAnswers) {
            const formatNewAnswers = newAnswers.map((obj) => {
                if (obj.indice) {
                    if (obj.indice != 1) {
                        const formatAnswer = {
                            ...obj,
                            id_pregunta: parseInt(obj.id_pregunta + '' + obj.indice),
                            metadata: {
                                texto_libre: obj?.metadata?.texto_libre.split('||')[0],
                                id_alternativas_escogidas: [parseInt(obj?.metadata?.texto_libre.split('||')[1])],
                            },
                        }
                        return formatAnswer
                    } else {
                        return obj
                    }
                }
            })
            this.record = { ...this.record, answers: formatNewAnswers }
            this.setShowAllAlternative()
            this.saveLocalStorage()
            this.generateInitialQuestionsDuplicate()
        },
        generateInitialQuestionsDuplicate() {
            this.record.answers.map((obj) => {
                if (!!obj.indice && obj.indice != 1) {
                    const largo = (obj.indice + '').length
                    const question = this.record.questions.find(
                        (el) => parseInt((obj.id_pregunta + '').slice(0, -largo)) == el.id_pregunta
                    )
                    if (question?.clonable) {
                        this.addQuestionDuplicate(question.id_pregunta, question?.id_pregunta_padre, true)
                    }
                }
            })
        },
        setShowAllAlternative() {
            const ids_to_hide = new Set()
            this.record.alternatives.forEach((alternative) => {
                if (alternative?.acciones?.show?.alternativas?.length) {
                    alternative.acciones.show.alternativas.forEach((id) => {
                        ids_to_hide.add(id)
                    })
                }
            })

            this.record.alternatives.forEach((alternative, index) => {
                if (this.record.alternatives[index].labels != '') {
                    this.record.alternatives[index].show = !Array.from(ids_to_hide).includes(alternative.id_alternativa)
                }
            })

            for (let answer of this.record.answers) {
                if (!answer?.metadata?.id_alternativas_escogidas?.length) continue
                for (let id_alternativa_escogida of answer.metadata.id_alternativas_escogidas) {
                    const alternative = this.record.alternatives.find((obj) => obj.id_alternativa == id_alternativa_escogida)
                    if (!alternative?.acciones?.show?.alternativas?.length) continue
                    for (let id_alternativa_a_mostrar of alternative.acciones.show.alternativas) {
                        this.record.alternatives = this.record.alternatives.map((obj) => {
                            if (obj.id_alternativa != id_alternativa_a_mostrar || obj.show) return obj
                            return { ...obj, show: true }
                        })
                    }
                }
            }

            this.saveLocalStorage()
        },
        setAnswer(newAnswer) {
            const index = this.record.answers.findIndex((obj) => obj.id_pregunta == newAnswer.id_pregunta)
            if (index != -1) this.record.answers.splice(index, 1)
            this.record.answers.push(newAnswer)
            this.record = { ...this.record, answers_unsaved: true }
            this.setShowAllAlternative()
            this.saveLocalStorage()
        },
        removeAnswerById(id_pregunta) {
            const index = this.record.answers.findIndex((obj) => obj.id_pregunta == id_pregunta)
            if (index != -1) {
                this.record.answers.splice(index, 1)
                this.record = { ...this.record, answers_unsaved: true }
                this.setShowAllAlternative()
                this.saveLocalStorage()
            }
        },
        setQuestionActive(question) {
            const index = this.record.questions_actives.findIndex((obj) => obj.etiqueta_pregunta == question.etiqueta_pregunta)
            index == -1 &&
                this.record.questions_actives.push({
                    seccion: question.seccion,
                    id_pregunta: question.id_pregunta,
                    etiqueta_pregunta: question.etiqueta_pregunta,
                })
            this.saveLocalStorage()
        },
        addQuestionDuplicate(id_pregunta, idPreguntaPadre, isDeleteable) {
            if (!id_pregunta) return
            const index = this.record.questions.findIndex((obj) => obj.id_pregunta == id_pregunta)
            const question = this.record.questions[index]
            const questions = this.record.questions.filter((obj) => obj.id_pregunta_base == id_pregunta)
            let newQuestion = {
                ...question,
                id_pregunta: parseInt(String(question?.id_pregunta_base) + (questions.length + 1)),
                etiqueta_pregunta: question?.etiqueta_pregunta + '-' + (questions.length + 1),
                id_pregunta_padre: idPreguntaPadre,
                multiple: false,
                deleteable: isDeleteable,
                clonable: false,
                indice: questions?.length + 1,
            }
            const newAlternatives = []
            let idPreguntasHijas = []
            if (newQuestion?.alternativas?.length) {
                for (let alternative of newQuestion?.alternativas) {
                    idPreguntasHijas = [...idPreguntasHijas, JSON.parse(alternative.id_preguntas_hijas)]
                    const idPreguntasHijasQuestion = JSON.parse(alternative.id_preguntas_hijas)
                    const newAlternative = {
                        ...alternative,
                        id_alternativa: parseInt(String(alternative?.id_alternativa) + (questions.length + 1)),
                        id_preguntas_hijas: idPreguntasHijasQuestion.length
                            ? JSON.stringify(
                                  idPreguntasHijasQuestion.map((obj) => parseInt(String(obj) + (questions.length + 1)))
                              )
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
            this.setQuestionActive(newQuestion)
            this.setAlternativesQuestionDuplicate(newQuestion, idPreguntasHijas)
            this.saveLocalStorage()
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
                    show: true,
                }
                this.record.alternatives.push(newAlternative)
            }
            if (!preguntas_hijas.length) return
            for (let pregunta_hija of preguntas_hijas) {
                this.addQuestionDuplicate(pregunta_hija[0], newQuestion.id_pregunta, false)
            }
        },
        deleteQuestionDuplicate(indice, grupo_id) {
            const questions = this.record.questions.filter((obj) => obj.grupo_id == grupo_id && obj.indice == indice)
            if (questions.length) {
                for (let questionToRemove of questions) {
                    const index = this.record.questions.findIndex((obj) => obj.id_pregunta == questionToRemove?.id_pregunta)
                    if (index != -1) {
                        this.removeQuestionActive(this.record.questions[index])
                        this.removeAnswerById(questionToRemove?.id_pregunta)
                        this.removeAlternativesByIdQuestion(questionToRemove?.id_pregunta)
                        this.record.questions.splice(index, 1)
                    }
                }
                this.saveLocalStorage()
            }
        },
        removeQuestionActive(question) {
            const index = this.record.questions_actives.findIndex((obj) => obj.id_pregunta == question.id_pregunta)
            if (index != -1) {
                this.record.questions_actives.splice(index, 1)
                this.saveLocalStorage()
            }
        },
        removeAlternativesByIdQuestion(id_pregunta) {
            const newAlternatives = []
            for (let alternative of this.record.alternatives) {
                if (alternative.id_pregunta != id_pregunta) {
                    newAlternatives.push(alternative)
                }
            }
            this.record = { ...this.record, alternatives: newAlternatives }
            this.saveLocalStorage()
        },
        setAlternative(newAlternative) {
            const index = this.record.alternatives.findIndex(
                (obj) => obj.id_pregunta == newAlternative.id_pregunta && obj.id_alternativa == newAlternative.id_alternativa
            )
            if (index != -1) this.record.alternatives.splice(index, 1)
            this.record.alternatives.push(newAlternative)
            this.saveLocalStorage()
        },
        setAlternatives(newAlternatives) {
            const oldAlternatives = this.record.alternatives.filter(
                (obj) => obj.id_pregunta != newAlternatives[0].id_pregunta || obj.origin == 'default'
            )
            oldAlternatives.push(...newAlternatives)
            this.record = { ...this.record, alternatives: oldAlternatives }
            this.saveLocalStorage()
        },
        saveAnswers() {
            this.record = { ...this.record, answers_unsaved: false }
            this.saveLocalStorage()
        },
        saveLocalStorage() {
            process.client && window.localStorage.setItem('record', JSON.stringify(this.record))
        },
    },
    getters: {
        all() {
            return this.record
        },
        info() {
            return this.record.info
        },
        currentSection() {
            return this.record.sections.find((obj) => obj.name == this.record.current_section)
        },
        animateSection() {
            return this.record.animate_section
        },
        questions() {
            return this.record.questions
        },
        sections() {
            return this.record.sections
        },
        questionsActive() {
            return this.record.questions_actives
        },
        alternatives() {
            return this.record.alternatives
        },
        answers() {
            return this.record.answers
        },
        data() {
            return this.record.data
        },
        answersUnsaved() {
            return this.record.answers_unsaved
        },
        loading() {
            return this.record.info.loading
        },
        getPercentToComplete() {
            const answeredQuestions = this.record.answers.filter((obj) => {
                const isValidQuestion = this.record.questions_actives.find(
                    (el) => el.id_pregunta == obj.id_pregunta && !el.pregunta?.includes('opcional')
                )
                if (isValidQuestion != undefined) {
                    return obj.metadata.id_alternativas_escogidas.length > 0 || obj.metadata.texto_libre != ''
                }
            })

            const activeQuestionsNotOpcional = this.record.questions_actives.filter((obj) => {
                return !obj.pregunta?.includes('opcional')
            })
            return ((answeredQuestions.length / activeQuestionsNotOpcional.length) * 100).toFixed(1)
        },
        getQuestionWithoutAnswer() {
            const answeredQuestions = this.record.questions_actives.filter((obj) => {
                const isValidQuestion = this.record.answers.find(
                    (el) => el.id_pregunta == obj.id_pregunta && !obj?.pregunta?.includes('opcional')
                )
                if (!isValidQuestion) return true
                if (!!isValidQuestion) {
                    return (
                        isValidQuestion.metadata.id_alternativas_escogidas.length == 0 &&
                        isValidQuestion.metadata.texto_libre == ''
                    )
                }
            })

            return answeredQuestions.map((obj) => {
                const question = this.record.questions.find((el) => el.id_pregunta == obj.id_pregunta)
                const formatSeccion = question?.seccion.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())
                return {
                    valid: !question.pregunta?.includes('opcional'),
                    msg: 'Sección: ' + formatSeccion + ' - Pregunta Nª' + question?.etiqueta_pregunta,
                }
            })
        },
    },
})

export const getRecordStructure = (data) => {
    const sections = []
    const questions = []
    const alternatives = []

    const icons = [
        { section_name: 'identificacion', icon: 'mdi:home-outline' },
        { section_name: 'marco_normativo', icon: 'ic:outline-gavel' },
        {
            section_name: 'usuarios(as)',
            icon: 'material-symbols:center-focus-weak',
        },
        { section_name: 'soporte_electronico', icon: 'material-symbols:support' },
        { section_name: 'identidad_digital', icon: 'material-symbols:fingerprint' },
        { section_name: 'notificaciones', icon: 'ic:outline-notifications-active' },
        {
            section_name: 'datos_y_documentos_requeridos',
            icon: 'material-symbols:folder-outline',
        },
        {
            section_name: 'informacion_adicional',
            icon: 'ic:outline-settings-suggest',
        },
    ]

    Object.keys(data).map((obj, index) => {
        Object.keys(data[obj]).map((section, i, array) => {
            sections.push({
                id: parseInt(obj),
                name: section,
                label: section
                    .replace(/\b\w/g, (c) => c.toUpperCase())
                    .replace(/_/g, ' ')
                    .replace(/on\b/, 'ón')
                    .replace(/requeridos\b/, '')
                    .replace('electronico', 'electrónico')
                    .replace('Usuarios(As)', 'Usuarios(as)'),
                icon: icons.find((obj) => obj.section_name == section)?.icon || 'ph:question',
                questions: 0,
                prev: parseInt(obj) == 0 ? null : Object.keys(data[parseInt(obj) - 1])[0],
                next: parseInt(obj) + 1 == Object.keys(data).length ? null : Object.keys(data[parseInt(obj) + 1])[0],
            })
            data[obj][section].map((question) => {
                const id = question.id_pregunta
                if (id == 64 || id == 98) {
                    questions.push({
                        ...question,
                        id_pregunta_base: question.id_pregunta,
                        deleteable: false,
                        grupo_id: 64,
                        indice: 1,
                    })
                } else if (id == 99) {
                    questions.push({
                        ...question,
                        id_pregunta_base: question.id_pregunta,
                        deleteable: false,
                        grupo_id: 43,
                        indice: 1,
                    })
                } else {
                    questions.push({
                        ...question,
                        id_pregunta_base: question.id_pregunta,
                        deleteable: false,
                        indice: 1,
                    })
                }
                question.alternativas.map((alternative) =>
                    alternatives.push({
                        seccion: section,
                        ...alternative,
                        origin: 'default',
                        id_preguntas_hijas: JSON.parse(alternative.id_preguntas_hijas) || [],
                    })
                )
            })
        })
    })
    return [sections, questions, alternatives]
}

const getQuestionsActive = (record, questions, alternatives) => {
    return questions?.reduce((questions_actives, question) => {
        // Set nested questions
        if (question?.id_pregunta_padre) {
            const answer = record?.answer?.find((obj) => obj.id_pregunta == question.id_pregunta_padre)
            if (!answer?.metadata?.id_alternativas_escogidas) return questions_actives

            const alternativesFilter = alternatives?.filter((obj) => obj.id_pregunta == question.id_pregunta_padre)
            const filterAlternative = answer?.metadata?.id_alternativas_escogidas?.reduce((filtered, obj) => {
                return filtered || alternativesFilter.find((el) => el.id_alternativa == obj)
            }, null)

            if (!filterAlternative?.id_preguntas_hijas?.length) return questions_actives

            const isNextQuestion = filterAlternative?.id_preguntas_hijas?.some((id) => id == question.id_pregunta)

            if (isNextQuestion) {
                return [
                    ...questions_actives,
                    {
                        seccion: question.seccion,
                        id_pregunta: question.id_pregunta,
                        etiqueta_pregunta: question.etiqueta_pregunta,
                        pregunta: question.pregunta,
                        tipo_pregunta_render: question.tipo_pregunta_render,
                    },
                ]
            }

            if (!isNextQuestion) {
                const index = questions_actives.findIndex((obj) => obj.etiqueta_pregunta == question.etiqueta_pregunta)
                if (index != -1) questions_actives.splice(index, 1)
            }
        }

        // Set question base
        if (question?.etiqueta_pregunta != '0') {
            questions_actives.push({
                seccion: question?.seccion,
                id_pregunta: question?.id_pregunta,
                etiqueta_pregunta: question?.etiqueta_pregunta,
                pregunta: question?.pregunta,
            })
        }
        return questions_actives
    }, [])
}
