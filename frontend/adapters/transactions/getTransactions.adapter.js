export const getTransactionsAdapter = (input) => {
    let labels = input.labels
    let datasets = input.datasets

    if (!datasets.length) return []

    let output = {
        labels: labels,
        datasets: [
            {
                label: 'Canal digital',
                fill: false,
                backgroundColor: 'blue',
                borderColor: 'blue',
                data: [],
            },
            {
                label: 'Canal presencial',
                fill: false,
                backgroundColor: 'orange',
                borderColor: 'orange',
                borderDash: [5, 5],
                data: [],
            },
            {
                label: 'Canal telefónico',
                fill: false,
                backgroundColor: 'red',
                borderColor: 'red',
                borderDash: [5, 5],
                data: [],
            },
            // {
            //   label: 'Módulos de autoatención',
            //   fill: false,
            //   backgroundColor: 'cyan',
            //   borderColor: 'cyan',
            //   data: [],
            // }
        ],
    }

    let numes = datasets.map((item) => item.mes)
    let meses = Math.max(...numes)

    let gdigital = datasets.filter((item) => item.canal == 1)
    let gpresencial = datasets.filter((item) => item.canal == 2)
    let gtelefonico = datasets.filter((item) => item.canal == 3)
    let gauto = datasets.filter((item) => item.canal == 4)

    let out_value = {
        'Canal digital': new Array(meses).fill(0),
        'Canal presencial': new Array(meses).fill(0),
        'Canal telefónico': new Array(meses).fill(0),
        // "Módulos de autoatención" : new Array(meses).fill(0),
    }

    let calendario = [
        { id: 1, text: 'enero' },
        { id: 2, text: 'febrero' },
        { id: 3, text: 'marzo' },
        { id: 4, text: 'abril' },
        { id: 5, text: 'mayo' },
        { id: 6, text: 'junio' },
        { id: 7, text: 'julio' },
        { id: 8, text: 'agosto' },
        { id: 9, text: 'septiembre' },
        { id: 10, text: 'octubre' },
        { id: 11, text: 'noviembre' },
        { id: 12, text: 'diciembre' },
    ]

    for (let i of gdigital) {
        let position = calendario.filter((item) => item.id == i.mes)
        for (var k in labels) {
            if (position[0].text == labels[k]) {
                out_value['Canal digital'][k] += i.cantidad
            }
        }
    }

    for (let i of gpresencial) {
        let position = calendario.filter((item) => item.id == i.mes)
        for (var k in labels) {
            if (position[0].text == labels[k]) {
                out_value['Canal presencial'][k] += i.cantidad
            }
        }
    }

    for (let i of gtelefonico) {
        let position = calendario.filter((item) => item.id == i.mes)
        for (var k in labels) {
            if (position[0].text == labels[k]) {
                out_value['Canal telefónico'][k] += i.cantidad
            }
        }
    }

    // for (let i of gauto) {
    //   let position = calendario.filter(item => item.id == i.mes)
    //   for (var k in labels) {
    //     if(position[0].text == labels[k]){
    //       out_value["Módulos de autoatención"][k] += i.cantidad
    //     }
    //   }
    // }

    output.datasets = [
        {
            label: 'Canal digital',
            fill: false,
            backgroundColor: 'blue',
            borderColor: 'blue',
            data: out_value['Canal digital'],
        },
        {
            label: 'Canal presencial',
            fill: false,
            backgroundColor: 'orange',
            borderColor: 'orange',
            borderDash: [5, 5],
            data: out_value['Canal presencial'],
        },
        {
            label: 'Canal telefónico',
            fill: false,
            backgroundColor: 'red',
            borderColor: 'red',
            borderDash: [5, 5],
            data: out_value['Canal telefónico'],
        },
        // {
        //   label: 'Módulos de autoatención',
        //   fill: false,
        //   backgroundColor: 'cyan',
        //   borderColor: 'cyan',
        //   data: out_value["Módulos de autoatención"],
        // }
    ]

    return output
}
