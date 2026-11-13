<template>
    <v-container fluid class="pa-0 mt-5">
        <v-row>
            <v-col>
                <CardsSection class="rounded-lg elevation-0 border-sm">
                    <TransitionsSlideX>
                        <v-row no-gutters>
                            <v-col>
                                <TextsTitleSection class="ley--title"> Ley de Transformación Digital </TextsTitleSection>
                            </v-col>
                        </v-row>
                        <v-row class="mt-4 mb-4" no-gutters>
                            <v-col>
                                <p class="title--compliance">Fase de preparación:</p>
                                <p class="subtitle--compliance" v-if="compliance.fecha_cierre" v-html="'Cumplida'"></p>
                                <p class="subtitle--compliance" v-else v-html="'Pendiente'"></p>
                            </v-col>
                            <v-col>
                                <p class="title--compliance">Fecha:</p>
                                <p class="subtitle--compliance" v-if="compliance.fecha_cierre">
                                    {{ moment(compliance?.fecha_cierre).format('DD/MM/YYYY') }}
                                </p>
                            </v-col>
                        </v-row>
                    </TransitionsSlideX>
                </CardsSection>
            </v-col>
        </v-row>
        <v-row>
            <v-col class="pa-0">
                <div class="d-flex flex-wrap justify-between align-center">
                    <v-col
                        :cols="index < 2 ? 6 : 12"
                        :sm="index < 2 ? 6 : 12"
                        v-for="(label, index) in labels"
                        :key="index"
                        :style="index !== labels.length - 1"
                    >
                        <v-card class="pa-8 rounded-lg elevation-0 border-sm">
                            <h4 class="">Nómina</h4>
                            <span class="number--stast value">{{ label.nomina.value }}</span>
                            <br />
                            <span class="detail--stats">
                                {{ label.name }}
                            </span>
                        </v-card>
                        <!-- <v-card class="pa-8">
                            <h4 class="ma-5">{{ label.name }}</h4>
                            <v-progress-linear color="blue-lighten-3" :model-value="label.digitalizacion.percent" :height="40">
                                <span class="progress-linear-value">{{ label.digitalizacion.percent }}%</span>
                            </v-progress-linear>

                            <div class="details my-5">
                                <div class="d-flex">
                                    <span class="label-with-dots">Nómina</span>
                                    <span class="dotted-line"></span>
                                    <span class="value">{{ label.nomina.value }}</span>
                                </div>
                                <div class="d-flex">
                                    <span class="label-with-dots">Cumplimiento estándar Ley TD</span>
                                    <span class="dotted-line"></span>
                                    <span class="value">{{ label.digitalizacion.value }}</span>
                                </div>
                            </div>
                        </v-card> -->
                    </v-col>
                </div>
            </v-col>
        </v-row>
    </v-container>
</template>

<script setup>
import moment from '~/utils/customMoment'
import { getComplianceStatus } from '~/services/periods/getComplianceStatus.service'
import { ref } from 'vue'
import { useSessionStore } from '~/stores/session.store'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { usableOaeId } from '~~/utils/sessionAuthHeaders'

const sessionStore = useSessionStore()

const month = moment().format('MMMM')

const props = defineProps({
    labels: { type: Array },
    oaeSelected: { type: Array },
    stats: { type: Array, default: [], required: true },
    loading: { type: Boolean },
})

const stats = ref(props.stats)
const labels = ref(props.labels)

const compliance = ref({})
const [loadingPeriodData, callToFetchPeriodData] = useFetchAndLoad()

onMounted(() => {
    getCompliance(props.oaeSelected)
})

const getCompliance = (oaeArg) => {
    const id = usableOaeId(oaeArg) ?? usableOaeId(props.oaeSelected) ?? usableOaeId(sessionStore.profile?.oae_id)
    if (id == null) return
    const fetch = async () => await callToFetchPeriodData(getComplianceStatus(id, sessionStore.user.rut))
    const success = (res) => {
        compliance.value = res.estado ? res : {}
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido obtener datos del periodo:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

watch(
    [() => props.stats, () => props.oaeSelected],
    ([newValue, newOae]) => {
        if (newValue?.length) {
            labels.value = [
                {
                    name: 'Procedimientos administrativos',
                    nomina: {
                        value: newValue[0].indicators[0].value,
                        percent: newValue[0].indicators[0].percent,
                    },
                    digitalizacion: {
                        value: newValue[1].indicators[0].value,
                        percent: newValue[1].indicators[0].percent,
                    },
                },
                {
                    name: 'Otras tramitaciones',
                    nomina: {
                        value: newValue[0].indicators[1].value,
                        percent: newValue[0].indicators[1].percent,
                    },
                    digitalizacion: {
                        value: newValue[1].indicators[1].value,
                        percent: newValue[1].indicators[1].percent,
                    },
                },
                {
                    name: 'Total de procedimientos administrativos y otras tramitaciones',
                    nomina: {
                        value: newValue[0].indicators[2].value,
                        percent: newValue[0].indicators[2].percent,
                    },
                    digitalizacion: {
                        value: newValue[1].indicators[2].value,
                        percent: newValue[1].indicators[2].percent,
                    },
                },
            ]
            stats.value = newValue
        }

        if (newOae) {
            getCompliance(newOae)
        }
    },
    { immediate: true }
)
</script>

<style lang="scss" scoped>
.title--compliance,
.detail--stats {
    font-weight: 400;
    font-size: 16px;
    line-height: 150%;
    letter-spacing: 0px;
}

.subtitle--compliance {
    font-weight: 500;
    font-size: 18px;
    line-height: 23.3px;
    letter-spacing: 0px;
}

.number--stast {
    font-weight: 500;
    font-size: 36px;
}

.card-content {
    min-height: 60px;
    position: relative;
    border: 1px, 1px, 1px, 3px;
    border-color: #a1d2ff;
    border-left-width: 6px;
    padding: 0 20px;
}

.v-card {
    .details {
        p {
            font-size: 14px;
            line-height: 2;
        }
    }
}

.v-card-item {
    padding: 0 !important;
}

.v-progress-linear__content {
    span {
        position: absolute;
        left: 2%;
        font-size: 15px;
    }
}

.label-with-dots {
    margin-right: 10px; /* Ajusta el margen derecho según necesites */
    display: inline-block;
}

.dotted-line {
    flex-grow: 1;
    border-bottom: 1px dotted #000;
    margin: 0 10px;
    white-space: nowrap;
}

.value {
    white-space: nowrap;
}

.ley--title {
    color: #000000 !important;
}
</style>
