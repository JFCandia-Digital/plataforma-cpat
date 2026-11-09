<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Estadísticas']" />

        <TransitionsSlideX>
            <v-row justify="space-between">
                <v-col sm="12" md="12" lg="12">
                    <CardsSection class="card-StatsGeneral">
                        <TextsTitleSection class="card-StatsGeneral--title mb-5">
                            Estadísticas de la institución
                        </TextsTitleSection>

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
                            @click:clear="clearAutocomplete"
                            clearable
                        ></v-autocomplete>
                    </CardsSection>
                </v-col>
            </v-row>
        </TransitionsSlideX>

        <TransitionsSlideX>
            <v-row class="justify-center mt-5" v-if="loadingData">
                <v-col cols="1">
                    <v-progress-circular
                        color="c_primary"
                        model-value="20"
                        :size="50"
                        :width="5"
                        indeterminate
                    ></v-progress-circular>
                </v-col>
            </v-row>
        </TransitionsSlideX>

        <CardsSection class="mt-5" v-if="!loadingData">
            <TransitionsSlideX>
                <div>
                    <v-row class="ma-5">
                        <v-col cols="auto" class="pa-0">
                            <TextsTitleSection> Cifras generales </TextsTitleSection>
                            <p class="my-2">
                                El equipo de trabajo informa la nómina de procedimientos administrativos y trámites, junto con sus
                                principales características
                            </p>
                        </v-col>
                    </v-row>
                    <v-row class="ma-5">
                        <v-col cols="12">
                            <v-tabs v-model="tabCifrasGenerales" color="c_primary" grow>
                                <v-tab v-for="(tab, i) of tabsOptions" :key="i" :value="'tab-generales-' + i">{{ tab }}</v-tab>
                            </v-tabs>

                            <v-divider></v-divider>

                            <v-window v-model="tabCifrasGenerales" class="mt-5">
                                <v-window-item value="tab-generales-0">
                                    <v-sheet class="pa-5">
                                        <v-row class="ma-5" justify="center">
                                            <v-col cols="12" lg="6" class="pa-4">
                                                <TextsSubtitleSection class="mb-5"> Total de registros </TextsSubtitleSection>

                                                <div class="chart-wrapper my-5" style="max-width: 400px; margin: 0 auto">
                                                    <DoughnutChart
                                                        v-if="total_registros?.labels?.length"
                                                        :labels="total_registros.labels"
                                                        :data="total_registros.datasets"
                                                    />
                                                </div>
                                            </v-col>

                                            <v-col cols="12" lg="6" class="pa-4">
                                                <TextsSubtitleSection class="mb-5">
                                                    Avance en digitalización
                                                </TextsSubtitleSection>

                                                <div class="chart-wrapper my-5" style="width: 100%">
                                                    <BarChart
                                                        v-if="avance_digitalizacion?.labels?.length"
                                                        :stacked="true"
                                                        :labels="avance_digitalizacion.labels"
                                                        :datasets="avance_digitalizacion.datasets"
                                                    />
                                                </div>
                                            </v-col>
                                        </v-row>
                                    </v-sheet>
                                </v-window-item>

                                <v-window-item value="tab-generales-1">
                                    <v-sheet class="pa-5">
                                        <v-row class="ma-5" justify="center">
                                            <v-col cols="12" lg="6" class="pa-4">
                                                <TextsSubtitleSection> Transacciones mensuales </TextsSubtitleSection>

                                                <div class="chart-wrapper my-5" style="width: 100%">
                                                    <LineChart
                                                        v-if="trx_anual?.labels?.length"
                                                        :labels="trx_anual.labels"
                                                        :datasets="trx_anual.datasets"
                                                    />
                                                </div>
                                            </v-col>

                                            <v-col cols="12" lg="6" class="pa-4">
                                                <TextsSubtitleSection class="d-none d-lg-block">
                                                    Transacciones anuales
                                                </TextsSubtitleSection>

                                                <div class="chart-wrapper my-5" style="width: 100%">
                                                    <BarChart
                                                        v-if="trx_mensual?.labels?.length"
                                                        :stacked="true"
                                                        :labels="trx_mensual.labels"
                                                        :datasets="trx_mensual.datasets"
                                                    />
                                                </div>
                                            </v-col>
                                        </v-row>
                                    </v-sheet>
                                </v-window-item>
                            </v-window>
                        </v-col>
                    </v-row>
                </div>
            </TransitionsSlideX>
        </CardsSection>

        <CardsSection class="mt-5" v-if="!loadingData">
            <TransitionsSlideX>
                <div>
                    <v-row class="ma-5">
                        <v-col cols="auto" class="pa-0">
                            <TextsTitleSection>
                                Estándares de la ley de Transformación Digital asociados a procedimientos administrativos
                            </TextsTitleSection>
                            <p class="my-2">
                                Los siguientes gráficos entregan la información de caracterización asociada a los estándares de la
                                Ley de Transformación Digital informados en el CPAT. Las estadísticas consideran sólo los
                                registros clasificados como procedimientos administrativos en la nómina institucional.
                            </p>
                        </v-col>
                    </v-row>
                    <v-row class="ma-5">
                        <v-col cols="12">
                            <v-tabs v-model="tabCifrasEstandares" color="c_primary" grow>
                                <v-tab v-for="(tab, i) of tabsOptionsEstandares" :key="i" :value="'tab-estandar-' + i">
                                    {{ tab }}
                                </v-tab>
                            </v-tabs>

                            <v-divider></v-divider>

                            <v-window v-model="tabCifrasEstandares" class="mt-5">
                                <v-window-item value="tab-estandar-0">
                                    <v-sheet class="pa-5">
                                        <v-row class="ma-5" justify="space-between">
                                            <TextsSubtitleSection>Mecanismo de autenticación digital</TextsSubtitleSection>
                                            <h5 class="my-2 text-body-1">
                                                El cumplimiento del estándar sólo considera a los procedimientos administrativos
                                                de función específica y se consideran validas las alternativas que indican la
                                                utilización de "ClaveÚnica", "Clave Tributaria", "Mecanismo de autenticación
                                                propio aprobado por SGD" y la opción "No se requiere autenticar digitalmente al
                                                usuario".
                                            </h5>
                                            <v-col cols="12" class="my-5 pa-0">
                                                <div class="chart-wrapper my-5">
                                                    <BarChart
                                                        v-if="mecanismo_autenticacion_digital?.labels?.length"
                                                        :stacked="true"
                                                        :horizontal="true"
                                                        :labels="mecanismo_autenticacion_digital?.labels"
                                                        :datasets="mecanismo_autenticacion_digital?.datasets"
                                                    />
                                                </div>
                                            </v-col>
                                        </v-row>
                                    </v-sheet>
                                </v-window-item>

                                <v-window-item value="tab-estandar-1">
                                    <v-sheet class="pa-5">
                                        <v-row class="ma-5" justify="center">
                                            <v-col cols="12" lg="12" class="my-5 pa-4">
                                                <TextsSubtitleSection>Ingreso de solicitudes</TextsSubtitleSection>

                                                <h5 class="my-2 text-body-1">
                                                    El cumplimiento del estándar considera a los procedimientos administrativos
                                                    cuyo ingreso de las solicitudes se realiza por "medios electrónicos" y la
                                                    opción "No aplica porque no considera ingreso de solicitudes".
                                                </h5>

                                                <div class="chart-wrapper my-5" style="width: 100%; overflow-x: auto">
                                                    <BarChart
                                                        v-if="ingreso_solicitudes?.labels?.length"
                                                        :stacked="true"
                                                        :horizontal="true"
                                                        :labels="ingreso_solicitudes.labels"
                                                        :datasets="ingreso_solicitudes.datasets"
                                                    />
                                                </div>
                                            </v-col>
                                        </v-row>
                                    </v-sheet>
                                </v-window-item>

                                <v-window-item value="tab-estandar-2">
                                    <v-sheet class="pa-5">
                                        <v-row class="ma-5" justify="center">
                                            <v-col cols="12" lg="12" class="my-5 pa-4">
                                                <TextsSubtitleSection> Comunicaciones oficiales </TextsSubtitleSection>

                                                <h5 class="my-2 text-body-1">
                                                    El cumplimiento del estándar considera a los procedimientos administrativos
                                                    cuyo envío de comunicaciones oficiales se "realiza por medio de la plataforma
                                                    Doc Digital" y/o "deja trazabilidad en la plataforma Doc Digital" y la opción
                                                    "No considera comunicaciones oficiales".
                                                </h5>

                                                <div class="chart-wrapper my-5">
                                                    <BarChart
                                                        v-if="comunicaciones_oficiales?.labels?.length"
                                                        :stacked="true"
                                                        :horizontal="true"
                                                        :labels="comunicaciones_oficiales.labels"
                                                        :datasets="comunicaciones_oficiales.datasets"
                                                    />
                                                </div>
                                            </v-col>
                                        </v-row>
                                    </v-sheet>
                                </v-window-item>

                                <!-- Notificaciones -->
                                <v-window-item value="tab-estandar-3">
                                    <v-sheet class="pa-5">
                                        <v-row class="ma-5" justify="center">
                                            <v-col cols="12" class="pa-4">
                                                <TextsSubtitleSection> Notificaciones</TextsSubtitleSection>
                                            </v-col>

                                            <v-col cols="12" lg="5" class="pa-4">
                                                <h5 class="my-2 text-body-1">
                                                    El cumplimiento del estándar considera a los procedimientos administrativos
                                                    que declaran requerir el envío de notificaciones.
                                                </h5>
                                                <div class="chart-wrapper my-5" style="max-width: 400px; margin: 0 auto">
                                                    <DoughnutChart
                                                        v-if="requiere_notificaciones?.labels?.length"
                                                        :labels="requiere_notificaciones.labels"
                                                        :data="requiere_notificaciones.datasets"
                                                    />
                                                </div>
                                            </v-col>

                                            <v-col cols="12" lg="7" class="pa-4">
                                                <h5 class="my-2 text-body-1">
                                                    La gráfica muestra el medio utilizado para notificar, se consideran el envío
                                                    por medios electrónicos cuando todas las etapas envían por este medio.
                                                </h5>
                                                <div class="chart-wrapper my-5">
                                                    <BarChart
                                                        v-if="medios_utilizados_en_etapas?.labels?.length"
                                                        :stacked="true"
                                                        :horizontal="true"
                                                        :labels="medios_utilizados_en_etapas?.labels"
                                                        :datasets="medios_utilizados_en_etapas?.datasets"
                                                    />
                                                </div>
                                            </v-col>

                                            <v-col cols="12" lg="7" class="pa-4">
                                                <h5 class="my-2 text-body-1">
                                                    El cumplimiento del estándar considera a los procedimientos administrativos
                                                    que notifican para todas las etapas declaradas a través de la plataforma del
                                                    notificador SGD o informan su trazabilidad.
                                                </h5>
                                                <div class="chart-wrapper my-5">
                                                    <BarChart
                                                        v-if="etapas_notificador?.labels?.length"
                                                        :stacked="true"
                                                        :horizontal="true"
                                                        :labels="etapas_notificador?.labels"
                                                        :datasets="etapas_notificador?.datasets"
                                                    />
                                                </div>
                                            </v-col>
                                        </v-row>
                                    </v-sheet>
                                </v-window-item>

                                <v-window-item value="tab-estandar-4">
                                    <v-sheet class="pa-5">
                                        <v-row class="ma-5" justify="center">
                                            <v-col cols="12" class="pa-4">
                                                <TextsSubtitleSection>Interoperabilidad</TextsSubtitleSection>
                                            </v-col>

                                            <v-col cols="12" lg="6" class="my-2 pa-4">
                                                <h5 class="my-2 text-body-1">
                                                    El cumplimiento del estándar considera a los procedimientos administrativos
                                                    que declaran requerir datos y/o documentos de otros órganos de la
                                                    administración del Estado.
                                                </h5>
                                                <div class="chart-wrapper my-5" style="max-width: 350px; margin: 0 auto">
                                                    <DoughnutChart
                                                        v-if="datos_documentos_requeridos?.labels?.length"
                                                        :labels="datos_documentos_requeridos.labels"
                                                        :data="datos_documentos_requeridos.datasets"
                                                    />
                                                </div>
                                            </v-col>

                                            <v-col cols="12" lg="6" class="my-2 pa-4">
                                                <h5 class="my-2 text-body-1">
                                                    El cumplimiento del estándar considera que todos los datos informados se
                                                    encuentran interoperando a través de la Red de Interoperabilidad del Estado o
                                                    informan su trazabilidad. Esta gráfica entrega un estado por procedimiento
                                                    administrativo.
                                                </h5>
                                                <div class="chart-wrapper my-5">
                                                    <BarChart
                                                        v-if="estado_interoperabilidad?.labels?.length"
                                                        :stacked="true"
                                                        :horizontal="true"
                                                        :labels="estado_interoperabilidad.labels"
                                                        :datasets="estado_interoperabilidad.datasets"
                                                    />
                                                </div>
                                            </v-col>

                                            <!-- <v-col cols="12" lg="6" class="my-2 pa-4">
                                                <h5 class="my-2 text-body-1">
                                                    El cumplimiento del estándar considera que los datos de los procedimientos
                                                    administrativos se intercambien a través de interoperabilidad electrónica.
                                                    Esta gráfica entrega el detalle de los datos informados.
                                                </h5>
                                                <div class="chart-wrapper my-5">
                                                    <BarChart
                                                        v-if="medio_interopera_electronicamente?.labels?.length"
                                                        :stacked="true"
                                                        :horizontal="true"
                                                        :labels="medio_interopera_electronicamente.labels"
                                                        :datasets="medio_interopera_electronicamente.datasets"
                                                    />
                                                </div>
                                            </v-col>

                                            <v-col cols="12" lg="6" class="my-2 pa-4">
                                                <h5 class="my-2 text-body-1">
                                                    El cumplimiento del estándar considera que los datos de los procedimientos administrativos se
                                                    intercambien a través de interoperabilidad electrónica mediante la Red de Interoperabilidad del
                                                    Estado o informen su trazabilidad. Esta gráfica entrega el detalle de los datos informados.
                                                </h5>
                                                <div class="chart-wrapper my-5">
                                                    <BarChart
                                                        v-if="medios_datos_documentos_requeridos?.labels?.length"
                                                        :stacked="true"
                                                        :horizontal="true"
                                                        :width="'100%'"
                                                        :labels="medios_datos_documentos_requeridos.labels"
                                                        :datasets="medios_datos_documentos_requeridos.datasets"
                                                    />
                                                </div>
                                            </v-col> -->
                                        </v-row>
                                    </v-sheet>
                                </v-window-item>

                                <v-window-item value="tab-estandar-5">
                                    <v-sheet class="pa-5">
                                        <v-row class="ma-5" justify="center">
                                            <v-col cols="12" class="my-2 pa-4">
                                                <TextsSubtitleSection> Expediente administrativo</TextsSubtitleSection>
                                            </v-col>

                                            <v-col cols="12" lg="12" class="pa-4">
                                                <h5 class="my-2 text-body-1">
                                                    El cumplimiento del estándar considera a los procedimientos administrativos
                                                    que indican contar con un "expediente electrónico".
                                                </h5>

                                                <div class="chart-wrapper my-5" style="width: 100%">
                                                    <BarChart
                                                        v-if="tipo_expediente?.labels?.length"
                                                        :stacked="true"
                                                        :horizontal="true"
                                                        :labels="tipo_expediente.labels"
                                                        :datasets="tipo_expediente.datasets"
                                                    />
                                                </div>
                                            </v-col>

                                            <v-col cols="12" lg="12" class="pa-4">
                                                <h5 class="my-2 text-body-1">
                                                    El cumplimiento del estándar considera a los procedimientos administrativos
                                                    que brindan acceso a los interesados al expediente electrónico.
                                                </h5>

                                                <div class="chart-wrapper my-5" style="width: 100%">
                                                    <BarChart
                                                        v-if="acceso_expediente?.labels?.length"
                                                        :stacked="true"
                                                        :horizontal="true"
                                                        :labels="acceso_expediente.labels"
                                                        :datasets="acceso_expediente.datasets"
                                                    />
                                                </div>
                                            </v-col>

                                            <v-col cols="12" lg="12" class="pa-4">
                                                <h5 class="my-2 text-body-1">
                                                    El cumplimiento del estándar considera a los procedimientos administrativos
                                                    que cuentan con los criterios mínimos del expediente electrónico en base a la
                                                    norma y guía técnica.
                                                </h5>

                                                <div class="chart-wrapper my-5" style="width: 100%">
                                                    <BarChart
                                                        v-if="expediente_electronico?.labels?.length"
                                                        :stacked="true"
                                                        :horizontal="true"
                                                        :labels="expediente_electronico?.labels"
                                                        :datasets="expediente_electronico?.datasets"
                                                    />
                                                </div>
                                            </v-col>
                                        </v-row>
                                    </v-sheet>
                                </v-window-item>
                            </v-window>
                        </v-col>
                    </v-row>
                </div>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>

<script setup>
import { ref } from 'vue'

/** components */
import BarChart from './components/BarChart.vue'
import LineChart from './components/LineChart.vue'
import DoughnutChart from './components/DoughnutChart.vue'

/** libraries */
import { useSessionStore } from '~~/stores/session.store'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'

/** Services */
import { getRecordsOAE } from '~/services/records/getRecordsOae.service'
import { getStatisticsService } from '~/services/statistics/getStatisticsSection.service'

const sessionStore = useSessionStore()

/** stats data */
const total_registros = ref(null)
const avance_digitalizacion = ref(null)
const comunicaciones_oficiales = ref(null)
const tipo_expediente = ref(null)
const acceso_expediente = ref(null)
const ingreso_solicitudes = ref(null)
const mecanismo_autenticacion_digital = ref(null)
const medios_utilizados_en_etapas = ref(null)
const requiere_notificaciones = ref(null)
const datos_documentos_requeridos = ref(null)
const estado_interoperabilidad = ref(null)
const medio_interopera_electronicamente = ref(null)
const medios_datos_documentos_requeridos = ref(null)
const trx_anual = ref(null)
const trx_mensual = ref(null)
const expediente_electronico = ref(null)
const etapas_notificador = ref(null)

/** select OAE */
const oaes_list = ref([])
const filterOae = ref({
    name: sessionStore.profile.oae,
    value: sessionStore.profile.oae_id,
})

/** variables reactivas */
const tabCifrasGenerales = ref('tabCifrasGenerales')
const tabCifrasEstandares = ref('tabCifrasEstandares')
const tabsOptions = ref(['Cifras generales', 'Transacciones'])
const tabsOptionsEstandares = ref([
    'Autenticación digital',
    'Ingreso de solicitudes',
    'Comunicaciones oficiales',
    'Notificaciones',
    'Interoperabilidad',
    'Expediente administrativo',
])

const [loadingData, callToFetchData] = useFetchAndLoad()

onMounted(async () => {
    getData()
    if ([1, 6, 7].includes(Number(sessionStore.profile?.profile?.profile_id))) {
        getOaes()
    }
})

watch(filterOae, (newVal, oldVal) => {
    if (!newVal) return

    getData(newVal.value)
})

const getData = (oae_id = null) => {
    const fetch = async () => await callToFetchData(getStatisticsService(oae_id ? oae_id : sessionStore.profile?.oae_id))
    const success = (data) => {
        total_registros.value = data?.cifras_generales?.total_registros ?? null
        avance_digitalizacion.value = data?.cifras_generales?.avance_digitalizacion ?? null
        comunicaciones_oficiales.value = data?.estandar_ley?.comunicaciones_oficiales ?? null
        tipo_expediente.value = data?.estandar_ley?.expediente_administrativo.tipo_expediente ?? null
        acceso_expediente.value = data?.estandar_ley?.expediente_administrativo.acceso_expediente ?? null
        ingreso_solicitudes.value = data?.estandar_ley?.ingreso_solicitudes ?? null
        mecanismo_autenticacion_digital.value = data?.estandar_ley?.mecanismo_autenticacion_digital ?? null
        medios_utilizados_en_etapas.value = data?.estandar_ley?.notificaciones?.medios_utilizados_en_etapas ?? null
        requiere_notificaciones.value = data?.estandar_ley?.notificaciones?.requiere_notificaciones ?? null
        datos_documentos_requeridos.value = data?.estandar_ley?.interoperabilidad?.datos_documentos_requeridos ?? null
        estado_interoperabilidad.value = data?.estandar_ley?.interoperabilidad?.estado_interoperabilidad ?? null
        medio_interopera_electronicamente.value = data?.estandar_ley?.interoperabilidad?.medio_interopera_electronicamente ?? null
        medios_datos_documentos_requeridos.value =
            data?.estandar_ley?.interoperabilidad?.medios_datos_documentos_requeridos ?? null
        trx_anual.value = data?.transacciones.trx_anual ?? null
        trx_mensual.value = data?.transacciones.trx_mensual ?? null
        expediente_electronico.value = data?.estandar_ley?.expediente_electronico ?? null
        etapas_notificador.value = data?.estandar_ley?.notificaciones?.etapas_notificador ?? null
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

const clearAutocomplete = () => {
    //TODO: clearAutocomplete
    // console.log('clearAutocomplete')
}
</script>

<style>
.card-StatsGeneral--title {
    font-size: 36px;
}
</style>
