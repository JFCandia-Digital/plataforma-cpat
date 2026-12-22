import moment from '~/utils/customMoment'

// El backend manda la hora de Chile etiquetada como GMT: moment.utc la deja tal cual, sin restar 3 horas.
const toMoment = (value) => (value ? moment.utc(value) : null)

export const getQuestionsAdapter = (inputData) => {
    const outputData = []

    for (let item of inputData) {
        outputData.push({
            id_pregunta: item.id_pregunta,
            pregunta: item.pregunta,
            descripcion_api: item.descripcion_api,
            tooltip_descripcion: item.tooltip_descripcion,
            fecha_actualizacion: toMoment(item.fecha_actualizacion),
            activo: item.activo,
        })
    }

    return outputData
}
