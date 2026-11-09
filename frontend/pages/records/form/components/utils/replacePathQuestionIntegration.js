export const replacePathQuestionIntegration = (question, questions, answers, alternatives, oae_id, ca_id) => {
    let path = question?.acciones?.integracion?.path?.slice(3)
    if (!path) return null

    if (/\{id_inst_abuelo\}/.test(question?.acciones?.integracion?.path)) {
        const parent = questions.find((obj) => obj.id_pregunta == question?.id_pregunta_padre)
        const answer = answers.find((obj) => obj.id_pregunta == parent?.id_pregunta_padre)
        const alternative = alternatives.find(
            (obj) => obj.labels == answer?.metadata?.texto_libre && obj.id_pregunta == parent?.id_pregunta_padre
        )
        if (alternative?.id_alternativa == null) return null
        const regex = /\{id_inst_abuelo\}/g
        path = path.replace(regex, alternative?.id_alternativa)
    }
    if (/\{id_inst_padre\}/.test(question?.acciones?.integracion?.path)) {
        const answer = answers.find((obj) => obj.id_pregunta == question?.id_pregunta_padre)
        const alternative = alternatives.find(
            (obj) => obj.labels == answer?.metadata?.texto_libre && obj.id_pregunta == question.id_pregunta_padre
        )
        if (alternative?.id_alternativa == null) return null
        const regex = /\{id_inst_padre\}/g
        path = path.replace(regex, alternative?.id_alternativa)
    }
    if (/\{id_inst\}/.test(question?.acciones?.integracion?.path)) {
        if (oae_id == null || oae_id === '') return null
        const regex = /\{id_inst\}/g
        path = path.replace(regex, oae_id)
    }
    if (/\{id_procedimiento\}/.test(question?.acciones?.integracion?.path)) {
        if (ca_id == null || ca_id === '') return null
        const regex = /\{id_procedimiento\}/g
        path = path.replace(regex, ca_id)
    }
    return path
}
