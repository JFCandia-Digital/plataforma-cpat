export const getScheduledTasksAdapter = (inputData) => {
    const outputData = []

    for (let item of inputData) {
        outputData.push({
            id: item.id,
            fecha_creacion: item.fecha_creacion,
            fecha_evento: item.fecha_evento,
            nombre_script: item.nombre,
            estado: item.estado,
        })
    }

    return outputData
}
