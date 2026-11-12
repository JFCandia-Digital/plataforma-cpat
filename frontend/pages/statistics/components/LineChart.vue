<template>
    <div class="chart-wrapper" :style="{ height: `${height}px`, width: '100%', margin: 'auto' }">
        <canvas ref="canvasLine" />
    </div>
</template>

<script setup>
import { Chart, LineController, LineElement, PointElement, CategoryScale, LinearScale, Tooltip, Legend } from 'chart.js'

Chart.register(LineController, LineElement, PointElement, CategoryScale, LinearScale, Tooltip, Legend)

const canvasLine = ref(null)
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
})

const createChart = () => {
    const colors = props.datasets.map((item) => item.backgroundColor)

    const styledDatasets = props.datasets.map((ds, i) => {
        const c = colors[i % colors.length]
        return {
            ...ds,
            fill: false,
            borderColor: c,
            backgroundColor: hexToRgba(c, 0.2),
            pointBackgroundColor: c,
            pointBorderColor: c,
            borderWidth: 3,
            tension: 0.35,
            cubicInterpolationMode: 'monotone',
            pointRadius: 1,
            pointHoverRadius: 1,
        }
    })

    chart = new Chart(canvasLine.value, {
        type: 'line',
        data: {
            labels: props.labels,
            datasets: styledDatasets,
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    align: 'center',
                    labels: {
                        usePointStyle: true,
                        pointStyle: 'circle',
                        boxWidth: 11,
                        padding: 25,
                        font: {
                            size: 9,
                        },
                    },
                },
            },
            scales: {
                y: {
                    beginAtZero: true,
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

const hexToRgba = (hex, alpha = 1) => {
    const r = Number.parseInt(hex.slice(1, 3), 16)
    const g = Number.parseInt(hex.slice(3, 5), 16)
    const b = Number.parseInt(hex.slice(5, 7), 16)
    return `rgba(${r}, ${g}, ${b}, ${alpha})`
}
</script>

<style scoped>
.chart-wrapper {
    height: 400px;
    width: 1024px;
}
</style>
