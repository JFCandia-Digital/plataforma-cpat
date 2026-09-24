export const getRecordAnswerAdapter = (inputData) => {
    //inputData = [...inputData].sort((a, b) => a.id_pregunta - b.id_pregunta)
    const outputData = []

    for (let i in inputData) {
        const answer = {
            id_pregunta: inputData[i].id_pregunta,
            metadata: inputData[i].metadata,
            indice: inputData[i].indice,
            rut_creador: inputData[i].rut_creador,
            fecha_creacion: customMoment.utc(inputData[i].fecha_creacion).format('YYYY-MM-DD HH:mm:ss') 
        }
        outputData.push(answer)
    }

    return outputData
}
