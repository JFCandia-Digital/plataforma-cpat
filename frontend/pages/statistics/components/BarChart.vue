<template>
    <div class="chart-wrapper" :style="{ height: `${height}px`, width: '100%', margin: 'auto' }">
        <canvas ref="canvasBar" />
    </div>
</template>

<script setup>
import { Chart, BarController, BarElement, CategoryScale, LinearScale, Tooltip, Legend } from 'chart.js'

Chart.register(BarController, BarElement, CategoryScale, LinearScale, Tooltip, Legend)

const canvasBar = ref(null)
let chart = null

const props = defineProps({
    labels: {
        type: Array,
        required: true,
    },
    datasets: {
        type: Array,
        required: true,
    },
    stacked: {
        type: Boolean,
        default: false,
    },
    horizontal: {
        type: Boolean,
        default: false,
    },
    options: {
        type: Object,
        default: () => ({}),
    },
    height: {
        type: [String, Number],
        default: 300,
    },
    width: {
        type: [String, Number],
        default: 550,
    },
})

const createChart = () => {
    chart = new Chart(canvasBar.value, {
        type: 'bar',
        data: {
            labels: props.labels,
            datasets: props.datasets,
        },
        options: {
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        align: 'start',
                        padding: 20,
                        usePointStyle: true,
                        pointStyle: 'circle',
                        font: {
                            size: 10,
                        },
                    },
                },
            },
            // legend: {
            //     align: 'end', // Alinea la caja de la leyenda a la derecha
            //     labels: {
            //         textAlign: 'right' // Alinea el texto dentro de cada etiqueta
            //     }
            // },
            responsive: true,
            maintainAspectRatio: false,
            indexAxis: props.horizontal ? 'y' : 'x',
            scales: {
                x: { stacked: props.stacked },
                // y: { stacked: props.stacked, beginAtZero: true },
                // x: {
                //     title: {
                //         display: true,
                //         text: 'Label Text',
                //         align: 'end' // Aligns title to the top for Y-axis or right for X-axis
                //     }
                // },
                y: {
                    // title: {
                    //     display: true,
                    //     text: 'Label Text',
                    //     align: 'end' // Aligns title to the top for Y-axis or right for X-axis
                    // },
                    stacked: props.stacked,
                    ticks: {
                        align: 'inner',
                        crossAlign: 'far',
                        mirror: false,
                        padding: 0,
                        labelOffset: 0,
                    },
                },
            },
            ...props.options,
        },
    })
}

onMounted(createChart)

onBeforeUnmount(() => {
    chart?.destroy()
})

watch(
    () => [props.labels, props.datasets],
    () => {
        if (!chart) return
        chart.data.labels = props.labels
        chart.data.datasets = props.datasets
        chart.update()
    },
    { deep: true }
)
</script>

<style scoped>
.chart-wrapper {
    height: 400px;
    width: 1024px;
}
</style>
