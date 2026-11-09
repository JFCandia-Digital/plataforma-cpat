<script setup>
import { ref } from 'vue'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { getPeriodsAdapter } from '~/adapters/periods/getPeriods.adapter'
import { getPeriodsService } from '~/services/periods/getPeriods.service'
import { getReportsService } from '~/services/reports/getReports.service'
import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()
const arrayLvl = ref(new Array(6))
const defaultCards = [
    {
        name: 'Resumen de instituciones',
        indicators: [
            {
                id: 0,
                name: `Estado de instituciones`,
                value: '0',
                percent: '0',
                total: '0',
            },
            {
                id: 1,
                name: 'Digitalización de Procedimientos Administrativos y Tramitaciones',
                value: '0',
                percent: '0',
                total: '0',
            },
        ],
    },
]
const cards = ref(defaultCards)

const [loadingItems, callToFetchData] = useFetchAndLoad()

onBeforeMount(() => {
    getData()
})

watch(
    () => cards.value,
    (newValue) => {
        cards.value = newValue
    }
)

const getData = () => {
    const fetch = async () => await callToFetchData(getReportsService('false', 0, true))
    const success = (data) => {
        if (Object.keys(data).length > 0) {
            cards.value = [data]
        }
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener las estadisticas generales:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}
const getLabel = (id, index) => {
    switch (id) {
        case 0:
            switch (index) {
                case 0:
                    return '-Instituciones formalizadas en el período'
                case 1:
                    return '-Instituciones pendientes'
                default:
                    break
            }

        default:
            break
    }
}
//TODO: Preguntar si el labeld e descripción varía según los registros a tomar en cuenta
const getText = (id, value, quantity) =>
    id < 1 ? `${value} de ${quantity} </br>instituciones` : `${value} digitales de</br> ${quantity} registros`
</script>

<template>
    <v-container fluid class="pa-0">
        <TransitionsSlideX>
            <v-row justify="space-between" v-if="!loadingItems">
                <v-col sm="12" md="12" lg="12" v-for="item in cards" :key="item.id">
                    <CardsSection>
                        <TextsTitleSection>{{ item.name }}</TextsTitleSection>
                        <v-row class="mt-4">
                            <v-col
                                v-for="{ id, name, value, percent, total } in item.indicators"
                                :key="name"
                                cols="12"
                                sm="6"
                                md="6"
                            >
                                <v-card class="card-content py-2" elevation="0">
                                    <TextsTextSection>{{ name }}</TextsTextSection>

                                    <div class="d-flex justify-space-evenly content-graph">
                                        <v-progress-circular
                                            class="my-3"
                                            rotate="360"
                                            size="200"
                                            width="15"
                                            :model-value="percent"
                                            color="var(--primary)"
                                        >
                                            <div class="d-flex flex-column align-center">
                                                <span class="text-title-graph"> {{ percent | 0 }}% </span>
                                                <span class="text-resume-graph" v-html="getText(id, value, total)"> </span>
                                            </div>
                                        </v-progress-circular>

                                        <div class="d-flex flex-column mt-4">
                                            <span
                                                class="mt-2"
                                                style="font-weight: 400; font-size: 14px"
                                                v-for="(_, number) in arrayLvl"
                                                :key="number"
                                            >
                                                {{ getLabel(id, number) }}
                                            </span>
                                        </div>
                                    </div>
                                </v-card>
                            </v-col>
                        </v-row>
                    </CardsSection>
                </v-col>
            </v-row>
        </TransitionsSlideX>
    </v-container>
</template>

<style lang="scss" scoped>
.card-content {
    border-color: var(--borderStatics);
    padding: 0 20px;
    border-top-width: 1px;
    border-right-width: 1px;
    border-bottom-width: 1px;
    border-left-width: 3px;
    border-top-left-radius: 0;
    border-bottom-left-radius: 0;
    border-top-right-radius: 10px;
    border-bottom-right-radius: 10px;
}

.text-title-graph {
    font-size: 40px;
    line-height: 39px;
    font-weight: 500;
    color: var(--primary);
}

.text-resume-graph {
    font-weight: 500;
    font-size: 17px;
    color: var(--textStaditics);
    line-height: 20px;
    text-align: center;
    margin-top: 10px;
}

@media screen and (max-width: 900px) {
    .content-graph {
        flex-direction: column;
        align-items: center;
    }
}
</style>
