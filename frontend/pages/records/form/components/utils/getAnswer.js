export const getAnswer = (answers, question, alternatives) => {
   
   
    const answer = answers.find((obj) => obj?.id_pregunta == question?.id_pregunta && obj?.indice == question?.indice)
   
    if (!!answer) {
        const metadata =
            (!!answer.metadata && answer.metadata.id_alternativas_escogidas[0] != undefined) ||
            (!!answer.metadata && answer.metadata.texto_libre != '')
                ? formatGetAnswer[question.tipo_respuesta_render](answer, question, alternatives)
                : null

            
        return metadata
    }
    return question.tipo_respuesta_render == 'multiple-options' ? [] : null
}

const formatGetAnswer = {
    'select-option': ({ metadata, indice, alternatives }, question) => {
        if (indice == 1) {
            if (!!question.alternativas.find((obj) => obj.id_alternativa == metadata.id_alternativas_escogidas[0])) {
                const { labels } = question.alternativas.find(
                    (obj) => obj.id_alternativa == metadata.id_alternativas_escogidas[0]
                )
                return labels
            }
        }
        return metadata.texto_libre
    },
    'select-option-integration': ({ metadata }, question, alternatives) => {
        return metadata.texto_libre
    },
    'select-option-no-search': ({ metadata, indice }, question, alternatives) => {
        if (indice === 1) {
            const { labels } = question.alternativas.find((obj) => obj.id_alternativa == metadata.id_alternativas_escogidas[0])
            return labels
        }
        return  metadata.texto_libre
    },
    'text': ({ metadata }, question, alternatives) => {
        return metadata.texto_libre
    },
    'number': ({ metadata }, question, alternatives) => {
        return metadata.texto_libre
    },
    'decimal': ({ metadata }, question, alternatives) => {
        return metadata.texto_libre
    },
    'date': ({ metadata }, question, alternatives) => {
        return metadata.texto_libre
    },
    'text-area': ({ metadata }, question, alternatives) => {
        return metadata.texto_libre
    },
    'radio-button': ({ metadata }, question, alternatives) => {
        return metadata.id_alternativas_escogidas[0]
    },
    'radio-button-card': ({ metadata }, question, alternatives) => {
        return metadata.id_alternativas_escogidas[0]
    },
    'multiple-options': ({ metadata }, question, alternatives) => {
        return Object.values(metadata.id_alternativas_escogidas).filter((id) =>
            alternatives.find((obj) => obj.id_alternativa == id && obj.show)
        )
    },
}
