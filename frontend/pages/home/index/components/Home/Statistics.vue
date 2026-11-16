<template>
    <CardsSection class="my-3">
        <TransitionsSlideX>
            <v-row>
                <v-col>
                    <div class="inline-flex">
                        <h1>Estadísticas de la institución</h1>
                    </div>
                </v-col>
            </v-row>
            <v-row>
                <v-col>
                    <v-card class="elevation-0 border-sm rounded-lg">
                        <v-card-item>
                            <v-card-title class="ley--title">Ley de Transformación Digital</v-card-title>
                        </v-card-item>

                        <v-card-text class="d-flex">
                            <v-sheet class="flex-1-0">
                                <p>Fase de preparación</p>
                                <h3>Cumplido</h3>
                            </v-sheet>
                            <v-sheet class="flex-1-0">
                                <p>Fecha</p>
                                <h3>30/06/2025</h3>
                            </v-sheet>
                        </v-card-text>
                    </v-card>
                </v-col>
            </v-row>
            <v-row>
                <v-col>
                    <h2>Porcentaje de digitalización</h2>
                    <InputsBtnTerciary
                        class="mt-1 px-0"
                        :event="openDialog"
                        :disabled="showModalCalculate"
                        :loading="showModalCalculate"
                    >
                        ¿Cómo se calcula?
                    </InputsBtnTerciary>
                </v-col>
            </v-row>

            <v-row>
                <v-col>
                    <StatsGeneralVue :loading="loadingData" :stats="stats.general" />
                </v-col>
            </v-row>
        </TransitionsSlideX>
    </CardsSection>
</template>

<script setup>
/** composables */
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'

/** components */
import StatsGeneralVue from './../Statistics/general/StatsGeneral.vue'

/** services */
import { getStatisticsService } from '~/services/reports/getStatistics.service'

const showModalCalculate = ref(false)
const stats = ref({ general: [], indicator: [] })

onMounted(() => {
    getStats()
})

const openDialog = () => {
    showModalCalculate.value = true
}

const [loadingData, callToFetchData] = useFetchAndLoad()
const getStats = () => {
    const fetch = async () => await callToFetchData(getStatisticsService(53))
    const success = (data) => {
        stats.value.general = data.items
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido obtener las estadisticas generales:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<style>
.ley--title {
    color: #000000 !important;
    font-weight: 500;
    font-size: 24px;
}
</style>
