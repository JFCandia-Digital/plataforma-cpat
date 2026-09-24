<script setup>
import StatsGeneralVue from './general/StatsGeneral.vue'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { getNoInstitutionsService } from '~/services/users/getInstitutions.service'
import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'
import { getStatisticsService } from '~/services/reports/getStatistics.service'
import { getRecordsOAE } from '~/services/records/getRecordsOae.service'
import ModalCalStatistic from './ModalCalStatistic.vue'

const sessionStore = useSessionStore()
const sectionAvailable = [/nómina/i, /digitalización/i, /fórmula/i]

const tab = ref(null)
const stats = ref({
    general: [],
    indicator: [],
})
const oaes_list = ref([])
const filterOae = ref({ name: sessionStore.profile.oae, value: sessionStore.profile.oae_id })

const props = defineProps({
    search: {
        type: Boolean,
        default: false,
    },
})
const [loadingData, callToFetchData] = useFetchAndLoad()

onMounted(() => {
    // Perfiles donde se activa el filtro: Admin(1) , Inv. General(6) , Inv. Ministerial(7)
    if ([1, 6, 7].includes(sessionStore?.profile?.profile?.profile_id)) {
        getOaes()
    } else {
        getStats()
    }
})

const replaceIndicatorName = (element, section) => {
    if (/totales/i.test(element.name)) {
        element.name = 'Total de procedimientos administrativos y otras tramitaciones'
    } else if (/trámites digitales/i.test(element.name)) {
        element.name = 'Otras tramitaciones digitales'
    } else if (/trámites/i.test(element.name)) {
        element.name = 'Otras tramitaciones'
    } else if (/total/i.test(element.name)) {
        element.name = 'Total de procedimientos administrativos y otras tramitaciones digitales'
    } else if (/procedimiento/i.test(element.name)) {
        element.name = section == 'Digitalización' ? 'Procedimientos administrativos digitales' : 'Procedimientos administrativos'
    }
    return element
}

const setOrderAndNameGeneral = (items) => {
    // console.log("setOrderAndNameGeneral");
    // console.log(items);

    const copyItems = [...items]
    let newOrder = []

    for (const iterator of copyItems) {
        if (sectionAvailable[0].test(iterator.name)) {
            newOrder = [
                replaceIndicatorName(iterator.indicators[1], iterator.name),
                replaceIndicatorName(iterator.indicators[2]),
                replaceIndicatorName(iterator.indicators[0]),
            ]
        }

        if (sectionAvailable[1].test(iterator.name)) {
            newOrder = [
                replaceIndicatorName(iterator.indicators[0], iterator.name),
                replaceIndicatorName(iterator.indicators[1]),
                replaceIndicatorName(iterator.indicators[2]),
            ]
        }
        iterator.indicators = newOrder
    }
    return copyItems
}

const applyFilter = (records) => records.filter((stat) => getSection(stat.name))

const getSection = (name) => sectionAvailable.some((section) => section.test(name))

const getStats = () => {
    const fetch = async () => await callToFetchData(getStatisticsService(filterOae.value ? filterOae.value.value : null))
    const success = (data) => {
        stats.value.general = data.items
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener las estadisticas generales:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const getOaes = () => {
    const fetch = async () => await callToFetchData(getRecordsOAE())
    const success = (res) => {
        const data = res

        oaes_list.value = data.map((obj) => ({ name: obj.value, value: obj.key }))
        // console.log("oae_list", oaes_list.value)
        getStats()
    }

    const failed = (err) => {
        if (err?.response && err.response?.data) {
            Object.keys(err.response.data).map((obj) => {
                alertsStore.setAlert({
                    type: 'failed',
                    text: err.response.data[obj],
                })
            })
        } else {
            alertsStore.setAlert({
                type: 'failed',
                text: 'No se han podido obtener las instituciones',
            })
        }
        throw 'ERROR: No se han podido obtener las instituciones:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

watch(
    () => filterOae.value,
    (newValue) => {
        stats.value.general = []
        stats.value.indicator = []
        getStats()
    }
)
</script>

<template>
    <v-container fluid class="pa-0">
        <TransitionsSlideX>
            <v-row justify="space-between">
                <v-col sm="12" md="12" lg="12">
                    <CardsSection class="card-StatsGeneral">
                        <TextsTitleSection class="card-StatsGeneral--title">Estadísticas de la institución</TextsTitleSection>

                        <div class="statistic--spacer" v-if="[1, 6, 7].includes(sessionStore.profile?.profile?.profile_id)"></div>
                        <v-autocomplete
                            v-if="[1, 6, 7].includes(sessionStore.profile?.profile?.profile_id)"
                            v-model="filterOae"
                            :items="oaes_list"
                            item-title="name"
                            item-value="value"
                            density="compact"
                            hide-detail
                            return-object
                            label="Seleccione Institución"
                            variant="outlined"
                            menu-icon="mdi:mdi-chevron-down"
                            clear-icon="mdi:mdi-close"
                            :loading="loadingData"
                            no-data-text="No hay datos disponibles"
                            clearable
                        ></v-autocomplete>

                        <!-- <p>Porcentaje de cumplimiento del Estándar Ley de Transformación Digital</p> -->

                        <ModalCalStatistic />

                        <TextsTitleSection>
                            <StatsGeneralVue :loading="loadingData" :stats="stats.general" :oaeSelected="filterOae" />
                        </TextsTitleSection>
                    </CardsSection>

                    <!-- <CardsSection>
                        <TextsTitleSection>Estadísticas principales de la institución</TextsTitleSection>
                        <ModalCalStatistic />
                        <div class="statistic--spacer" v-if="[1, 6, 7].includes(sessionStore.profile?.profile?.profile_id)"></div>
                        <v-autocomplete
                            v-if="[1, 6, 7].includes(sessionStore.profile?.profile?.profile_id)"
                            v-model="filterOae"
                            :items="oaes_list"
                            item-title="name"
                            item-value="value"
                            density="compact"
                            hide-detail
                            return-object
                            label="Seleccione Institución"
                            variant="outlined"
                            menu-icon="mdi:mdi-chevron-down"
                            clear-icon="mdi:mdi-close"
                            :loading="loadingData"
                            no-data-text="No hay datos disponibles"
                            clearable
                        ></v-autocomplete>

                   
                        <TextsTitleSection>
                            <StatsGeneralVue :loading="loadingData" :stats="stats.general" />
                        </TextsTitleSection>
                    </CardsSection> -->
                </v-col>
            </v-row>
        </TransitionsSlideX>
    </v-container>
</template>

<style lang="scss">
.tab {
    width: 200px;
    text-transform: inherit;
    font-size: 16px;
    font-weight: 400;
}
.statistic--spacer {
    padding: 0.7rem;
}

.card-StatsGeneral {
    .card-StatsGeneral--title {
        color: #000000 !important;
        font-size: 36px !important;
    }
}
</style>
