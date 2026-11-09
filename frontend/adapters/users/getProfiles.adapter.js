export const getProfilesAdapter = (inputData) => {
    const outputData = []

    for (let item of inputData) {
        const policies = []
        for (let policie of item.permisos) {
            policies.push({
                domain_id: policie.modulo_id,
                domain: policie.modulo,
                view: policie.ver,
                create: policie.agregar,
                edit: policie.editar,
                delete: policie.eliminar,
                soft_delete: policie.borrar,
                download: policie.descargar,
                valid_to_send: policie.validar_enviar,
                policies: policie.policiticas,
                path: policie.politicas,
            })
        }

        outputData.push({
            profile_id: item.id,
            label: item.etiqueta,
            description: item.descripcion,
            name: item.nombre,
            policies,
        })
    }
    return outputData
}
