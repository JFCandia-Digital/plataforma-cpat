import moment from '~/utils/customMoment'

export const getResourceAdapter = (data) => {
   
    let records = [...data.items]
    
    records = records.map((item) => ({
        ...item,
        date_formated:  moment.utc(new Date(item.publication_date), 'DD-MM-YYYY hh:mm').format('DD-MM-YYYY HH:mm'),
    }))

  
    
    return records
}
