export const getPeriodsOaesDetailAdapter = (inputData) => {
    const outputData = []

    for (let item of inputData) {
        outputData.push({
            id: item.periodo_id,
            period_name: item.nombre_periodo,
            oae_id: item.oae_id,
            state_id: item.estado_id,
            oae: item.oae,
            state: item.estado,
            enabled: item.habilitado,
            ministerio: item.ministerio,
        })
    }

    return outputData
}
