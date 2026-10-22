
<template>
    <div ref="wrapperRef" class="chart-wrapper" :style="{ height: `${height}px`, width: '100%', margin: 'auto' }">
        <canvas ref="canvasRef" />
    </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import { Chart, DoughnutController, ArcElement, Tooltip, Legend } from 'chart.js'

Chart.register(DoughnutController, ArcElement, Tooltip, Legend)

const props = defineProps({
    labels: { type: Array, required: true },
    data: { type: Array, required: true },
    backgroundColor: {
        type: Array,
        default: () => ['#6929C4', '#000070', '#009D9A', '#ef4444', '#06b6d4'],
    },
    height: { type: [Number, String], default: 300 },
    options: { type: Object, default: () => ({}) },
})

const canvasRef = ref(null)
const wrapperRef = ref(null)
let chart = null
let resizeObserver = null

const createChart = () => {
    // console.log(props)
    if (chart || !canvasRef.value) return

    chart = new Chart(canvasRef.value, {
        type: 'doughnut',
        data: {
            labels: props.labels,
            datasets: [
                {
                    data: props.data,
                    backgroundColor: props.backgroundColor,
                    borderWidth: 0,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: '65%',
            layout: {
                padding: {
                    left: 0,
                    right: 0,
                    bottom: 20,
                },
            },
            plugins: {
                legend: {
                    position: 'bottom',
                    align: 'center',
                    labels: {
                        padding: 8,
                        boxWidth: 8,
                        usePointStyle: true,
                        pointStyle: 'circle',
                        font: {
                            size: 10,
                        },
                        boxHeight: 8,
                    },
                },
            },
            ...props.options,
        },
        plugins: [
            {
                id: 'custom_canvas_spacing',
                beforeInit: (chart) => {
                    const originalFit = chart.legend.fit
                    chart.legend.fit = function () {
                        originalFit.bind(chart.legend)()
                        this.height += 40 // Aumenta este número si quieres MÁS espacio
                    }
                },
            },
        ],
    })
}

const observeSizeAndRender = () => {
    resizeObserver = new ResizeObserver((entries) => {
        const { width, height } = entries[0].contentRect

        // Solo renderiza cuando hay tamaño real
        if (width > 0 && height > 0) {
            createChart()
            resizeObserver.disconnect()
        }
    })

    resizeObserver.observe(wrapperRef.value)
}

onMounted(() => {
    observeSizeAndRender()
})

onBeforeUnmount(() => {
    resizeObserver?.disconnect()
    chart?.destroy()
    chart = null
})

watch(
    () => [props.labels, props.data],
    () => {
        // console.log('cambia')
        if (!chart) return
        chart.data.labels = props.labels
        chart.data.datasets[0].data = props.data
        chart.update()
    },
    { deep: true }
)
</script>

<style scoped>
.chart-wrapper {
    width: 100%;
}
</style>
