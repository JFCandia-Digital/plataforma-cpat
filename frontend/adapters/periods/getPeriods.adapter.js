export const getPeriodsAdapter = (inputData) => {
    const outputData = []

    for (let item of inputData) {
        outputData.push({
            id: item.id,
            periodo: item.nombre,
            fecha_inicial: item.fecha_inicio,
            fecha_final: item.fecha_fin,
        })
    }

    return outputData
}
