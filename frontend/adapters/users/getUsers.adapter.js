export const getUsersAdapter = (inputData) => {
    const outputData = []
    for (let item of inputData.sort((a, b) => new Date(b.fecha_actualizacion) - new Date(a.fecha_actualizacion))) {
        const index = outputData.findIndex((obj) => obj.rut == item.rut)
        if (index != -1) {
            outputData[index].profiles.push({
                oae_id: item.oae_id,
                oae: item.oae,
                profile_id: item.perfil_id,
                profile: item.perfil_etiqueta,
            })
        } else {
            outputData.push({
                rut: item.rut,
                short_name: (item.nombres.substring(0, 1) + item.apellidos.substring(0, 1)).toUpperCase(),
                full_name: item.nombres + ' ' + item.apellidos,
                profiles: [
                    {
                        oae_id: item.oae_id,
                        oae: item.oae,
                        profile_id: item.perfil_id,
                        profile: item.perfil_etiqueta,
                    },
                ],
                status: item.estado,
            })
        }
    }

    return outputData.map((obj) => {
        return { ...obj, search: JSON.stringify(obj.profiles) }
    })
}
