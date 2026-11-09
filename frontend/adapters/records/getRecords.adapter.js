export const getRecordsAdapter = (inputData) => {
    const outputData = []
    if (!inputData?.items) return outputData

    for (let c of inputData.items) {
        const recordType = [
            { value: 'PA', desc: 'PA no Trámite' },
            { value: 'PT', desc: 'PA Trámite' },
            { value: 'TR', desc: 'Trámite' },
            { value: null, desc: null },
        ]

        outputData.push({
            id: c.id,
            code: c.codigo_procedimiento,
            name: c.nombre_proceso_administrativo,
            level: c.nivel_digitalizacion,
            type_record: c.tipo_procedimiento,
            type_record_label: recordType.find((obj) => obj.value == c.tipo_procedimiento).desc || '--',
            state: c.estado == 'Eliminado' ? 'Borrado' : c.estado,
            updated_at: c.fecha_actualizacion,
            created_at: c.fecha_creacion,
            digital: c.digital,
        })
    }

    return outputData.sort((a, b) => b.updated_at - a.updated_at)
}
