export const setAnswer = (value, question, answers, rut, alternatives, fecha_creacion) => {
    let metadata

    if (value != '' && value != null && value != [] && value != undefined) {
        metadata = formatSetAnswer[question.tipo_respuesta_render](value, question, alternatives)
    } else if (value == '' && question.id == 2) {
        metadata = answers.find((obj) => obj.id_pregunta == 2).metadata
    } else {
        metadata = { id_alternativas_escogidas: [], texto_libre: '' }
    }

    if (answers.map((item) => item.id_pregunta).includes(question?.id_pregunta)) {
        const old_fecha_creacion = answers.filter((item) => item.id_pregunta == question?.id_pregunta)
        const answer = {
            id_pregunta: question?.id_pregunta,
            tipo_respuesta_render: question?.tipo_respuesta_render,
            rut_creador: rut,
            metadata,
            indice: question?.indice,
            fecha_creacion: old_fecha_creacion[0].fecha_creacion,
        }
        return answer
    } else {
        const answer = {
            id_pregunta: question?.id_pregunta,
            tipo_respuesta_render: question?.tipo_respuesta_render,
            rut_creador: rut,
            metadata,
            indice: question?.indice,
            fecha_creacion: customMoment(new Date()).utcOffset('-0300').format('YYYY-MM-DD HH:mm:ss'),
        }
        return answer
    }
}

// En preguntas clonadas (indice > 1) el id de la alternativa lleva el índice como sufijo
// (1 dígito hasta el 9, 2 desde el 10): se quita para obtener el id de la alternativa base.
const getBaseAlternativeId = (alternative, indice) => {
    if (indice > 1) {
        const suffixLength = indice >= 10 ? 2 : 1
        return Number.parseInt(alternative.toString().slice(0, -suffixLength), 10)
    }
    return alternative
}

const formatSetAnswer = {
    'select-option': (value, { alternativas }, alternatives) => {
        const alternative = alternatives.find((obj) => obj.labels == value)

        return {
            id_alternativas_escogidas: [alternative?.id_alternativa],
            texto_libre: alternative?.labels,
        }
    },
    'select-option-integration': (value, { alternativas, indice, id_pregunta }, alternatives) => {
        let alternative
        //Al tener el mismo label toma el indice que no es
        //console.log(id_pregunta, '>----->')
        if ([842, 84].includes(id_pregunta)) {
            const alter = alternatives.filter((obj) => obj.labels == value)
            alternative = alter.find((element) => element.id_pregunta == id_pregunta)
        } else if (id_pregunta === 64 || ~~(id_pregunta / 10) === 64 || ~~(id_pregunta / 100) === 64) {
            alternative = alternatives.find((obj) => obj.labels == value)
            // console.log(alternative, '---------->')
        } else {
            alternative = alternatives.find((obj) => obj.labels == value && obj.id_pregunta == id_pregunta)
            // console.log(alternative, '---------->')
        }

        return {
            id_alternativas_escogidas: [alternativas[0].id_alternativa],
            texto_libre: alternative?.labels,
            outer:
                typeof alternativas[0]?.id_alternativa_selected === 'number'
                    ? [alternativas[0]?.id_alternativa_selected]
                    : undefined,
        }
    },
    'select-option-no-search': (value, { alternativas, seccion }, alternatives) => {
        const alternative = alternatives.find((obj) => obj.labels == value && obj.seccion == seccion)
        const indice = alternative?.orden_alternativa - 1 || 0

        return {
            id_alternativas_escogidas: [alternative?.id_alternativa],
            texto_libre: alternative?.labels,
            outer:
                typeof alternativas[indice]?.id_alternativa_selected === 'number'
                    ? [alternativas[indice]?.id_alternativa_selected]
                    : undefined,
        }
    },
    text: (value, { id_pregunta, indice }, alternatives) => {
        const alternative = alternatives.find((obj) => obj.id_pregunta == id_pregunta)?.id_alternativa
        const id_alternativa = getBaseAlternativeId(alternative, indice)
        return { id_alternativas_escogidas: [id_alternativa], texto_libre: value }
    },
    number: (value, { id_pregunta }, alternatives) => {
        const id_alternativa = alternatives.find((obj) => obj.id_pregunta == id_pregunta)?.id_alternativa
        return { id_alternativas_escogidas: [id_alternativa], texto_libre: value }
    },
    decimal: (value, { id_pregunta }, alternatives) => {
        const alternative = alternatives.find((obj) => obj.id_pregunta == id_pregunta)
        return {
            id_alternativas_escogidas: [alternative?.id_alternativa],
            texto_libre: value,
        }
    },
    date: (value, { id_pregunta }, alternatives) => {
        const alternative = alternatives.find((obj) => obj.id_pregunta == id_pregunta)
        return {
            id_alternativas_escogidas: [alternative?.id_alternativa],
            texto_libre: value,
        }
    },
    'text-area': (value, { id_pregunta }, alternatives) => {
        const alternative = alternatives.find((obj) => obj.id_pregunta == id_pregunta)
        return {
            id_alternativas_escogidas: [alternative?.id_alternativa],
            texto_libre: value,
        }
    },
    'radio-button': (value, { alternativas }, alternatives) => {
        const alternative = alternatives.find((obj) => obj.id_alternativa == value)
        return {
            id_alternativas_escogidas: [alternative?.id_alternativa],
            texto_libre: alternative?.labels,
        }
    },
    'radio-button-card': (value, { alternativas }, alternatives) => {
        const alternative = alternatives.find((obj) => obj.id_alternativa == value)
        const indice = alternative?.orden_alternativa - 1 || 0
        return {
            id_alternativas_escogidas: [alternative?.id_alternativa],
            texto_libre: alternative?.labels,
            outer:
                typeof alternativas[indice]?.id_alternativa_selected === 'number'
                    ? [alternativas[indice]?.id_alternativa_selected]
                    : undefined,
        }
    },
    'multiple-options': (value, { alternativas }, alternatives) => {
        return {
            id_alternativas_escogidas: [...Object.values(value)],
            texto_libre: '',
        }
    },
}
