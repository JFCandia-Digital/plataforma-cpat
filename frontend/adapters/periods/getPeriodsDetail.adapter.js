export const getPeriodsDetailAdapter = (inputData) => {
    const outputData = {
        id: inputData.periodo_id,
        period_name: inputData.nombre,
        transaction: inputData.transacciones,
        start_date: inputData.fecha_inicio,
        end_date: inputData.fecha_fin,
        disabled_questions: inputData.preguntas_deshabilitadas,
        state: inputData.estado,
        enabled: inputData.habilitado,
        profile: inputData.perfil_cierre,
        nivel: inputData.nivel_notificacion,
    }

    return outputData
}
