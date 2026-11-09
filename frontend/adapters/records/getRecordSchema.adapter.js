export const getRecordSchemaAdapter = (data) => {
    const sections = []
    const questions = []
    const alternatives = []

    const icons = [
        { section_name: 'identificacion', icon: 'mdi:home-outline' },
        { section_name: 'marco_normativo', icon: 'ic:outline-gavel' },
        {
            section_name: 'usuarios(as)',
            icon: 'material-symbols:center-focus-weak',
        },
        { section_name: 'soporte_electronico', icon: 'material-symbols:support' },
        { section_name: 'identidad_digital', icon: 'material-symbols:fingerprint' },
        { section_name: 'notificaciones', icon: 'ic:outline-notifications-active' },
        {
            section_name: 'datos_y_documentos_requeridos',
            icon: 'material-symbols:folder-outline',
        },
        {
            section_name: 'informacion_adicional',
            icon: 'ic:outline-settings-suggest',
        },
    ]

    Object.keys(data).map((obj, index) => {
        Object.keys(data[obj]).map((section, i, array) => {
            sections.push({
                id: parseInt(obj),
                name: section,
                label: section
                    .replace(/\b\w/g, (c) => c.toUpperCase())
                    .replace(/_/g, ' ')
                    .replace(/on\b/, 'ón')
                    .replace(/requeridos\b/, '')
                    .replace('electronico', 'electrónico')
                    .replace('Usuarios(As)', 'Usuarios(as)')
                    .trim(),
                icon: icons.find((obj) => obj.section_name == section)?.icon || 'ph:question',
                questions: 0,
                prev: parseInt(obj) == 0 ? null : Object.keys(data[parseInt(obj) - 1])[0],
                next: parseInt(obj) + 1 == Object.keys(data).length ? null : Object.keys(data[parseInt(obj) + 1])[0],
            })
            data[obj][section].map((question) => {
                questions.push({
                    ...question,
                    id_pregunta_base: question.id_pregunta,
                    deleteable: false,
                    indice: 1,
                    show: false,
                })
                question.alternativas.map((alternative) =>
                    alternatives.push({
                        seccion: section,
                        ...alternative,
                        origin: 'default',
                        id_preguntas_hijas: JSON.parse(alternative.id_preguntas_hijas) || [],
                    })
                )
            })
        })
    })
    return [sections, questions, alternatives]
}
