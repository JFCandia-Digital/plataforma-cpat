export const getProfilesTableAdapter = (inputData) => {
    const outputData = []
    for (let item of inputData) {
        for (let profile of item?.perfiles) {
            outputData.push({
                oae: item.oae,
                oae_id: item.oae_id,
                perfil: profile.perfil_etiqueta,
                perfil_id: profile.perfil_id,
            })
        }
    }

    return outputData
}
