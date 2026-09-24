
export const getInstitutionsAdapter = (data) => {
   
    let records = [...data]
    
    records = records.map((item) => ({
        ...item,
        data: [item.descripcion,item.id , item.codigo],
    }))
    
    return records
}
