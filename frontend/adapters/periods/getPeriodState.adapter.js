export const getPeriodStateAdapter = (inputData) => {
    let outputData = {
        ...inputData,
        completedTransactions: inputData.transacciones_completado,
        completedRecords: inputData.caracterizacion_completado,
    }
    return outputData
}
