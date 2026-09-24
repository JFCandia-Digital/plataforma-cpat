<template>
    <div class="chart-wrapper" :style="{ width: `${width}px`, margin: 'auto' }">
        <canvas ref="canvasRef" />
    </div>
</template>
  
<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { Chart, BarController, BarElement, CategoryScale, LinearScale, Tooltip, Legend } from 'chart.js'

Chart.register(BarController, BarElement, CategoryScale, LinearScale, Tooltip, Legend)

const canvasRef = ref(null)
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
    options: {
        type: Object,
        default: () => ({}),
    },
    height: {
        type: [String, Number],
        default: 350,
    },
    width: {
        type: [String, Number],
        default: 550,
    },
})

const createChart = () => {
    chart = new Chart(canvasRef.value, {
        type: 'bar',
        data: {
            labels: props.labels,
            datasets: props.datasets,
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: true,
                },
            },
            plugins: {
                legend: {
                    labels: {
                        font: {
                            size: 14,
                        },
                    },
                },
            },
        },
    })
}

onMounted(createChart)

onBeforeUnmount(() => {
    chart?.destroy()
})
</script>



<style scoped>
.chart-wrapper {
    height: 400px;
}
</style>
