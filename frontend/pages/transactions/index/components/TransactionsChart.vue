<script setup>
import { ref, watch, onBeforeUnmount } from 'vue'
import Chart from 'chart.js/auto'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { getTransactionsService, getArchivosService } from '~~/services/transactions'
import { getTransactionsAdapter } from '~~/adapters/transactions/getTransactions.adapter.js'
import { useSessionStore } from '~~/stores/session.store'
import { useAsync } from '~/composables/useAsync'
import { isPeriodDisabled } from '~/utils/periodStatus'

const sessionStore = useSessionStore()
const [loading, callToFetch] = useFetchAndLoad()

const refreshChart = ref(0)
const chartCanvas = ref(null)
const resData = ref(null)
const loadingChart = ref(null)
const outPeriod = ref(false)
const showGraph = ref(sessionStore.transactiongraph)
const hasTransactions = ref(true)

const nombre_archivo = ref(null)

// Instancia de Chart.js: se destruye al desmontar para liberar el canvas y sus listeners.
let chartInstance = null

onMounted(() => {
    loadingChart.value = true
    outPeriod.value = isPeriodDisabled(sessionStore?.period)
    getDataChart()
})

onBeforeUnmount(() => {
    chartInstance?.destroy()
})

const getDataChart = () => {
    const fetch = async () => await callToFetch(getTransactionsService())

    const success = (res) => {
        let data = getTransactionsAdapter(res)
        resData.value = data.datasets
        hasTransactions.value = Boolean(data?.datasets)
        config.value.data = data
        chartInstance?.destroy()
        chartInstance = new Chart(process.client && chartCanvas.value, config.value)
        loadingChart.value = false
    }
    const failed = (err) => {
        loadingChart.value = false
        if (err?.response?.data?.message == 'Fuera del periodo definido') {
            outPeriod.value = true
        }
        throw new Error('Error al obtener los datos de transacciones:: ' + err)
    }

    useAsync(fetch, success, failed, () => {})
}

const config = ref({
    type: 'line',
    data: { labels: [], datasets: [] },
    options: {
        responsive: true,
        interaction: {
            mode: 'index',
            intersect: false,
        },
        plugins: {
            legend: {
                position: 'bottom',
            },
        },
        scales: {
            x: {
                grid: {
                    display: false,
                },
                display: true,
                title: {
                    display: true,
                    text: 'Periodo',
                },
            },
            y: {
                grid: {
                    display: false,
                },
                display: true,

                beginAtZero: true,

                title: {
                    display: true,
                    text: 'Cantidad de transacciones',
                },
            },
        },
    },
})
</script>

<template>
    <!-- hasTransactions: {{ hasTransactions }} -->
    <div v-if="!hasTransactions">
        <text-main style="text-align: center; padding: 24px"> No se han cargado transacciones para está institución </text-main>
    </div>
    <div v-else>
        <div v-if="!outPeriod">
            <!-- Periodo abierto -->
            <div v-if="sessionStore.all.transaction?.nombre_archivo">
                <!-- La institución cargó el archivo de transacciones -->
                <div v-if="showGraph">
                    <!-- gráfico activo -->
                    <canvas style="width: 700px; height: 350px; margin: 24px 0px" :key="refreshChart" ref="chartCanvas"></canvas>
                </div>
                <div v-if="!showGraph">
                    <!-- gráfico inactivo -->
                    <canvas
                        style="
                            width: 700px;
                            height: 350px;
                            margin: 24px 0px;
                            opacity: 0.4;
                            cursor: not-allowed;
                            pointer-events: none;
                        "
                        :key="refreshChart"
                        ref="chartCanvas"
                    ></canvas>
                </div>
            </div>
            <div v-else>
                <text-main style="text-align: center; padding: 24px">
                    No se han cargado transacciones en este período de actualización
                </text-main>
            </div>
        </div>
        <div v-if="outPeriod">
            <!-- Periodo cerrado -->
            <canvas
                style="width: 700px; height: 350px; margin: 24px 0px; opacity: 0.4; cursor: not-allowed; pointer-events: none"
                :key="refreshChart"
                ref="chartCanvas"
            ></canvas>
        </div>
    </div>

    <!-- <text-main style="text-align: center; padding: 24px" v-show="outPeriod">
        Fuera de periodo definido
    </text-main> -->

    <div class="flex flex-col items-center justify-center content-center justify-items-center" v-show="loadingChart">
        <div style="width: 70px">
            <svg
                version="1.1"
                id="L9"
                xmlns="http://www.w3.org/2000/svg"
                xmlns:xlink="http://www.w3.org/1999/xlink"
                x="0px"
                y="0px"
                viewBox="0 0 100 100"
                enable-background="new 0 0 0 0"
                xml:space="preserve"
            >
                <path
                    fill="#0f69c4"
                    d="M73,50c0-12.7-10.3-23-23-23S27,37.3,27,50 M30.9,50c0-10.5,8.5-19.1,19.1-19.1S69.1,39.5,69.1,50"
                >
                    <animateTransform
                        attributeName="transform"
                        attributeType="XML"
                        type="rotate"
                        dur="1s"
                        from="0 50 50"
                        to="360 50 50"
                        repeatCount="indefinite"
                    />
                </path>
            </svg>
        </div>
    </div>
</template>
