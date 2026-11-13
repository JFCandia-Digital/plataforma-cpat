<script setup>
import { safeRichText } from '~/helpers/richText'
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'
import { useSessionStore } from '~/stores/session.store'
import { useRouter } from '#imports'
import { getReportsService } from '~/services/reports/getReports.service'
import { getReportsUrlService } from '~/services/reports/getReportsUrl.service'
import { getCronStatusService } from '~/services/reports/getCronStatus.service'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAlertsStore } from '~/stores/alerts.store'

/** service */
import { getContent } from '~~/services/content/content.service'

/** variables reactivas */
const content = ref(0)

const alertsStore = useAlertsStore()
const sessionStore = useSessionStore()
const env = useRuntimeConfig()
const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))

const router = useRouter()
const selectedType = ref({})
const InstitutionalStatus = ref(false)
const InstitutionType = ref('')
const reports = ref(null)
const reportsError = ref('')
const [loading, callToFetch] = useFetchAndLoad()

const options = [
    { value: 'Municipios', title: 'Municipios' },
    { value: 'Nivel central', title: 'Nivel central' },
]

onBeforeMount(async () => {
    content.value = await getContent(13)
})

onMounted(() => {
    getReports()
    // Si se refrescó la página con un reporte en proceso, se retoma la consulta de estado.
    const processing = sessionStore.reportsprocessing
    if (processing?.cron_id) {
        if (!processing.started_at)
            sessionStore.setReportsProcessing({
                ...processing,
                started_at: Date.now(),
            })
        getStatus()
    }
})

onBeforeUnmount(() => {
    clearTimeout(pollTimer)
})

if (!usePolicie('view_reports') || blockedByMissingTeam(sessionStore.period)) router.push('/auth/access-denied')

const getReports = () => {
    const fetch = async () => await callToFetch(getReportsService())
    const success = (data) => {
        reportsError.value = ''
        const items = Array.isArray(data?.items) ? data.items : null
        if (!items) {
            reports.value = []
            reportsError.value = 'No se pudo cargar el listado de reportes. Vuelve a abrir la página.'
            return
        }
        for (var i in items) {
            selectedType.value[items[i].id] = [null, null, null]
        }
        reports.value = items
        InstitutionalStatus.value = data.institutional_status
        InstitutionType.value = data.institucion?.tipo || ''
    }
    const failed = () => {
        reports.value = []
        reportsError.value = 'No se pudo cargar el listado de reportes. Vuelve a abrir la página.'
        alertsStore.setAlert({
            type: 'failed',
            text: 'No se pudo cargar el listado de reportes.',
        })
    }
    useAsync(fetch, success, failed, () => {})
}

const formatFilter = (input) => {
    let procesedfilter = []
    switch (input[0]) {
        case 'Mes':
            for (let i = 0; i < input[1].options.length; i++) {
                let aux = {
                    value: input[1].options[i].mes_id,
                    title: input[1].options[i].mes,
                }
                procesedfilter.push(aux)
            }
            break
        case 'Periodo':
            for (let i = 0; i < input[1].options.length; i++) {
                let aux = {
                    value: input[1].options[i].id,
                    title: input[1].options[i].periodo,
                }
                procesedfilter.push(aux)
            }
            break
        case 'Fecha':
            for (let i = 0; i < input[1].options.length; i++) {
                let item = input[1].options[i]
                procesedfilter.push({
                    value: { year: item.year, month: item.month },
                    title: item.label && item.year ? `${item.label} ${item.year}` : item.fecha || item,
                })
            }
            break
        default:
            console.log('pase al default')
            for (let i = 0; i < input[1].options.length; i++) {
                let aux = { value: input[1].options[i], title: input[1].options[i] }
                procesedfilter.push(aux)
            }
            break
    }
    return procesedfilter
}

// Reportes con intento de exportación: desde ahí se muestran los "Campo obligatorio".
const showErrors = ref({})

// Un filtro "de texto" (no numérico) es el tipo de reporte; uno numérico es año/mes/período.
const isText = (value) => Number.isNaN(Number(value))

const removeNullKeys = (obj) => {
    Object.keys(obj).forEach((k) => obj[k] == null && delete obj[k])
    return obj
}

const hasMissingFilters = (report, selected) =>
    Object.entries(report?.filtros || {}).some((entry, index) => Validate(entry, selected?.[index]).length > 0)

const buildOneFilterParams = (filters, format) => {
    const textFirst = isText(filters[0])
    const aux = removeNullKeys({
        filters: textFirst ? filters[0] : null,
        year: textFirst ? null : filters[0],
    })
    aux['format'] = format
    return aux
}

const buildTwoFiltersParams = (report, filters, format) => {
    const names = Object.keys(report?.filtros || {})
    const pick = (name) => filters[names.indexOf(name)]
    const textFirst = isText(filters[0])
    const fecha = pick('Fecha')
    return {
        filters: pick('Seleccione tipo de reporte') || (textFirst ? filters[0] : filters[1]),
        year: fecha?.year ?? (textFirst ? filters[1] : filters[0]),
        ...(fecha?.month && { month: fecha.month }),
        format,
    }
}

const buildThreeFiltersParams = (filters, format) => {
    const textFirst = isText(filters[0])
    return {
        filters: textFirst ? filters[0] : filters[1],
        year: textFirst ? filters[2] : filters[0],
        month: textFirst ? filters[1] : filters[0],
        format,
    }
}

// Arma los parámetros del reporte según cuántos filtros quedaron seleccionados.
const buildReportParams = (report, filters, format) => {
    if (filters == null) return {}
    removeNullKeys(filters)
    const builders = {
        0: () => ({ format }),
        1: () => buildOneFilterParams(filters, format),
        2: () => buildTwoFiltersParams(report, filters, format),
        3: () => buildThreeFiltersParams(filters, format),
    }
    return builders[Object.keys(filters).length]?.() ?? {}
}

const saveDatacsv = (id, format) => {
    // Filtros obligatorios según `required` de cada reporte (cpat.reportes.filtros).
    const report = reports.value?.find((r) => r.id === id)
    const filters = selectedType.value[`${id}`]
    if (hasMissingFilters(report, filters)) {
        showErrors.value[id] = true
        return
    }

    const aux = buildReportParams(report, filters, format)

    if ([17, 18].includes(id)) {
        aux.period = isText(filters[0]) ? filters[1] : filters[0]
    }

    aux['format'] = format
    const fetch = async () => await callToFetch(getReportsUrlService(id, aux))
    const success = (data) => {
        sessionStore.setReportsProcessing({
            id: id,
            cron_id: data.job_id,
            started_at: Date.now(),
        })

        // window.open(data.link, '_blank')
        getStatus()
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido descargar el reporte:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const Validate = (e, i) => {
    // == null: saveDatacsv borra las posiciones vacías y quedan como undefined.
    if (e[1]?.required && i == null) {
        return ['Campo obligatorio']
    } else return []
}

const openUrl = () => {
    window.open(sessionStore.reportsresult?.url, '_blank')
    sessionStore.setReportsResult([])
}

// Tiempo máximo esperando un reporte antes de cortar la consulta y avisar.
const MAX_WAIT_MS = 10 * 60 * 1000
let pollTimer = null

const getStatus = () => {
    clearTimeout(pollTimer)
    const fetch = async () => await callToFetch(getCronStatusService(sessionStore.reportsprocessing.cron_id))
    const success = (data) => {
        if (data.status == 'finished') {
            sessionStore.setReportsResult({
                id: sessionStore.reportsprocessing.id,
                url: data.result,
            })
            alertsStore.setAlert({
                type: 'success',
                text: 'Reporte procesado',
            })
            sessionStore.setReportsProcessing([])
            return
        } else if (['failed', 'error', 'stopped', 'canceled'].includes(data.status)) {
            sessionStore.setReportsResult({
                id: sessionStore.reportsprocessing.id,
                url: data.result,
            })
            alertsStore.setAlert({
                type: 'failed',
                text: data.error || 'Error al procesar el reporte',
            })
            sessionStore.setReportsProcessing([])
            sessionStore.setReportsResult([])
            return
        } else {
            const startedAt = sessionStore.reportsprocessing?.started_at || Date.now()
            if (Date.now() - startedAt > MAX_WAIT_MS) {
                alertsStore.setAlert({
                    type: 'failed',
                    text: 'Error al procesar el reporte',
                })
                sessionStore.setReportsProcessing([])
                sessionStore.setReportsResult([])
                return
            }
            pollTimer = setTimeout(() => {
                getStatus()
            }, 3000)
        }
    }
    const failed = (err) => {
        alertsStore.setAlert({
            type: 'failed',
            text: 'Error al actualizar',
        })
        sessionStore.setReportsProcessing([])
        sessionStore.setReportsResult([])

        throw new Error('ERROR: Error al obtener el reporte:: ' + err)
    }

    useAsync(fetch, success, failed, () => {})
}

const validateButton = (item, selectedType) => {
    if (item.requeridos?.length == 2 && selectedType[`${item.id}`]?.length == 2) {
        return true
    }

    if (item.requeridos?.length == 1 && Number.isNaN(Number(selectedType[`${item.id}`][0])) && item.requeridos[0] == 'Año') {
        return true
    }

    return false
}
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Reportes']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row justify="space-between">
                    <v-col sm="12" md="12" lg="12">
                        <TextsTitleSection>{{ content.title }} </TextsTitleSection>
                        <TextsTextSection>
                            <!-- {{ content.content }} -->
                            <div v-html="safeRichText(content.content)"></div>
                        </TextsTextSection>
                        <div class="mt-5 mx-0 px-0" v-if="reports == null">
                            <v-skeleton-loader type="article"></v-skeleton-loader>
                            <v-skeleton-loader type="article"></v-skeleton-loader>
                        </div>
                        <TextsTextSection v-else-if="reportsError" class="mt-5">{{ reportsError }}</TextsTextSection>

                        <div
                            v-if="reports?.length > 0"
                            v-for="(item, index) in reports"
                            :key="index"
                            style="width: 100%; margin: 30px 0"
                        >
                            <!-- <div
                                v-if="
                                    ([17].includes(item.id) && InstitutionalStatus == true) ||
                                    ![17].includes(item.id) ||
                                    (!['MUN', 'mun', 'Municipalidad', 'municipalidad'].includes(InstitutionType) && [10].includes(item.id))
                                    "
                            > -->
                            <div>
                                <TextsSubtitleSection class="my-2">{{ item.nombre }}</TextsSubtitleSection>
                                <TextsTextSection>{{ item.descripcion }}</TextsTextSection>

                                <div v-for="(item2, index2) in Object.entries(item.filtros || {})">
                                    <v-select
                                        v-if="item.filtros !== null"
                                        :label="!!item2[0] ? item2[0] : ''"
                                        :aria-label="!!item2[0] ? item2[0] : ''"
                                        class="my-3 select"
                                        :style="'width: 100%'"
                                        variant="outlined"
                                        :density="
                                            !sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'
                                        "
                                        v-model="selectedType[item.id][index2]"
                                        :error-messages="
                                            showErrors[item.id] ? Validate(item2, selectedType[item.id][index2]) : []
                                        "
                                        :clearable="false"
                                        :items="formatFilter(item2)"
                                        item-title="title"
                                        item-value="value"
                                        menu-icon="mdi:mdi-chevron-down"
                                        clear-icon="mdi:mdi-close"
                                        :disabled="false"
                                        :no-data-text="'No hay resultados'"
                                    ></v-select>
                                </div>

                                <!-- <InputsSelect
                                    class="my-3"
                                    v-if="item.filtros !== null"
                                    v-for="(item2, index2) in Object.entries(item.filtros || {})"
                                    :name="'type_report'"
                                    :columnName="'title'"
                                    :columnValue="'title'"
                                    :items="formatFilter(item2)"
                                    :label="!!item2[0] ? item2[0] : ''"
                                    :event="() => {}"
                                    :labelBold="false"
                                    v-model="selectedType[item.id][index2]"
                                ></InputsSelect> -->

                                <!-- <InputsSelect
                                    class="my-3"
                                    v-else
                                    v-show="false"
                                    :name="'type_report'"
                                    :columnName="'value'"
                                    :columnValue="'title'"
                                    :items="[1, 2]"
                                    :label="test"
                                    :event="() => {}"
                                    v-model="selectedType"
                                    :labelBold="false"
                                ></InputsSelect> -->

                                <v-row justify="end">
                                    <v-col
                                        v-if="
                                            usePolicie('download_reports') &&
                                            item.id !== sessionStore.reportsprocessing?.id &&
                                            item.id !== sessionStore.reportsresult?.id
                                        "
                                        cols="auto"
                                        style="display: flex; gap: 8px"
                                    >
                                        <InputsBtnPrimary
                                            v-show="item.formatos.includes('csv')"
                                            :event="() => saveDatacsv(item.id, 'csv')"
                                        >
                                            CSV
                                        </InputsBtnPrimary>

                                        <InputsBtnPrimary
                                            v-show="item.formatos.includes('xlsx')"
                                            :event="() => saveDatacsv(item.id, 'xlsx')"
                                        >
                                            Excel
                                        </InputsBtnPrimary>
                                        <InputsBtnPrimary
                                            v-show="item.formatos.includes('zip')"
                                            :event="() => saveDatacsv(item.id, 'zip')"
                                        >
                                            Zip
                                        </InputsBtnPrimary>
                                        <InputsBtnPrimary
                                            v-show="item.formatos.includes('pdf')"
                                            :event="() => saveDatacsv(item.id, 'pdf')"
                                        >
                                            Pdf
                                        </InputsBtnPrimary>
                                    </v-col>
                                    <v-col
                                        v-if="item.id === sessionStore.reportsprocessing?.id"
                                        cols="auto"
                                        style="display: flex; gap: 8px"
                                    >
                                        <div style="height: 40px; display: flex; flex-direction: row; gap: 12px">
                                            <p>Procesando...</p>
                                            <v-progress-circular :size="20" indeterminate color="c_primary"></v-progress-circular>
                                        </div>
                                    </v-col>
                                    <v-col
                                        v-if="item.id === sessionStore.reportsresult?.id"
                                        cols="auto"
                                        style="display: flex; gap: 8px"
                                    >
                                        <InputsBtnPrimary :event="() => openUrl()"> Descargar </InputsBtnPrimary>
                                    </v-col>
                                </v-row>

                                <div
                                    style="
                                        display: flex;
                                        flex-direction: column;
                                        gap: 8px;
                                        padding: 16px 0px;
                                        padding: 16px 0px;
                                        border-bottom: 1px solid #00135a;
                                    "
                                ></div>
                            </div>
                        </div>
                    </v-col>
                </v-row>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>
