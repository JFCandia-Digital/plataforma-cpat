import { menuItems } from "~/components/layout/menu"

export const getSelectOptions = (data, column) => {
    //console.log({data, column})
    const labeltype = {
        "PA no Trámite": "Procedimiento FC",
        "PA Trámite": "Procedimiento FE",
        "Trámite": "Otras tramitaciones"
    }

    if (column == 'type_record_label') {
        const response = data
            .map((obj) => obj[column])
            .filter((obj) => obj != null)
            .filter((obj, index, self) => index === self.findIndex((t) => t === obj))
        return response
            .sort((a, b) => b - a)
            .map((obj) => {
                return { name: labeltype[obj] }
            })
    } else if (column === 'digital') {
        const response = [...new Set(data.map((items) => { return items[column] ? 'Sí' : 'No' }))];
        return response
            .sort((a, b) => b - a)
            .map((obj) => {
                return { name: obj }
            })
    } else {
        const response = data
            .map((obj) => obj[column])
            .filter((obj) => obj != null)
            .filter((obj, index, self) => index === self.findIndex((t) => t === obj))
        return response
            .sort((a, b) => b - a)
            .map((obj) => {
                return { name: obj }
            })
    }

}

export const getSelectOptionsInto = (data, column) => {
    const response = data
        .flatMap((obj) => obj.profiles.map((profile) => profile[column]))
        .filter((value) => value != null)
        .filter((value, index, self) => index === self.findIndex((v) => v === value))
        .sort()
        .map((value) => {
            return { name: value }
        })

    return response
}

export const onFilterTable = (data, { textFilter, selectFilters = null }, into = null) => {
    let handleData = [...data]

    if (textFilter) {
        if (textFilter.includes(' ')) {
            for (let t in textFilter.split(' ')) {
                if (textFilter.split(' ')[t].includes(':')) {
                    handleData = (!t ? data : handleData).filter((obj) =>
                        obj[textFilter.split(' ')[t].split(':')[0]]
                            .toLowerCase()
                            .includes(textFilter.split(' ')[t].split(':')[1].toLowerCase())
                    )
                } else {

                    handleData = (!t ? data : handleData).filter((obj) =>
                        Object.keys(obj).some((field) =>
                            obj[field].toString().toLowerCase().includes(textFilter.split(' ')[t].toLowerCase())
                        )
                    )
                }
            }
        } else {
            if (textFilter.includes(':')) {
                handleData = data.filter((obj) =>
                    obj[textFilter.split(':')[0]].toLowerCase().includes(textFilter.split(':')[1].toLowerCase())
                )
            } else {
                handleData = data.filter((obj) =>
                    Object.keys(obj).some(
                        (field) => obj[field] && obj[field].toString().toLowerCase().includes(textFilter.toLowerCase())
                    )
                )
            }
        }
    }

    if (!into) {
        for (let { column, value } of selectFilters) {
            handleData = [...handleData].filter((obj) => obj[column] == value)
        }
    } else {
        for (let { column, value } of selectFilters) {
            handleData = [...handleData].filter((obj) => {
                return obj[into].some((objInto) => {
                    return objInto[column] === value
                })
            })
        }
    }

    return handleData
}


export const onFilterTableInstitution = (data, { textFilter, selectFilters = null }, into = null) => {
    let handleData = [...data]

    if (textFilter) {
        if (textFilter.includes(' ')) {

            for (let t in textFilter.split(' ')) {

                if (textFilter.split(' ')[t].includes(':')) {

                    handleData = (!t ? data : handleData).filter((obj) =>
                        obj[textFilter.split(' ')[t].split(':')[0]]
                            .toLowerCase()
                            .includes(textFilter.split(' ')[t].split(':')[1].toLowerCase())
                    )
                } else {

                    handleData = (!t ? data : handleData).filter((obj) =>
                        Object.keys(obj).some((field) => {

                            if (obj[field] != null) {
                                return (obj[field].toString().toLowerCase().includes(textFilter.split(' ')[t].toLowerCase()))
                            }

                        }

                        )
                    )
                }
            }
        } else {
            if (textFilter.includes(':')) {
                handleData = data.filter((obj) =>
                    obj[textFilter.split(':')[0]].toLowerCase().includes(textFilter.split(':')[1].toLowerCase())
                )
            } else {
                handleData = data.filter((obj) =>
                    Object.keys(obj).some(
                        (field) => obj[field] && obj[field].toString().toLowerCase().includes(textFilter.toLowerCase())
                    )
                )
            }
        }
    }

    if (!into) {
        for (let { column, value } of selectFilters) {
            handleData = [...handleData].filter((obj) => obj[column] == value)
        }
    } else {
        for (let { column, value } of selectFilters) {
            handleData = [...handleData].filter((obj) => {
                return obj[into].some((objInto) => {
                    return objInto[column] === value
                })
            })
        }
    }

    return handleData
}