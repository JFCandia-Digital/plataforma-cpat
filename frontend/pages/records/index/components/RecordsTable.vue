<script setup>
import { Icon } from '@iconify/vue'
import { VDataTable } from 'vuetify/labs/VDataTable'
import RecordActionsTable from './RecordActionsTable.vue'
import { getRecordsService } from '~/services/records/getRecords.service'
import { getRecordsAdapter } from '~/adapters/records/getRecords.adapter'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'
import { getSelectOptions, onFilterTable } from '~~/utils/table.utility'
import { useRecordStore } from '~/stores/record.store'
import { useRouter } from '#imports'
import { getPeriodsStatusService } from '~/services/periods/getPeriodsStatus.service'
import { getPeriodStateAdapter } from '~/adapters/periods/getPeriodState.adapter'

const recordStore = useRecordStore()
const router = useRouter()

const sessionStore = useSessionStore()

// Show components
const showAdvancedFilters = ref(false)

// Data
const items = ref([])
const handleItems = ref([])

// Filters
const textFilter = ref('')
const selectFilters = ref([])

// Pagination
const itemsPerPage = ref(50)
const numPage = ref(1)
const refreshPagination = ref(0)
const props = defineProps({
    filterOae: {
        type: Number,
    },
})

onMounted(() => {
    getData()
})

const pageCount = computed(() => {
    return Math.ceil(handleItems.value.length / itemsPerPage.value)
})

const [loadingPeriodData, callToFetchPeriodData] = useFetchAndLoad()
const getPeriodData = () => {
    const fetch = async () =>
        await callToFetchPeriodData(getPeriodsStatusService(sessionStore.profile.oae_id, sessionStore.user.rut))
    const success = (res) => {
        if (getPeriodStateAdapter(res)?.habilitado) {
            sessionStore.setPeriodActive({
                ...sessionStore.period,
                ...getPeriodStateAdapter(res),
            })
        } else {
            sessionStore.setPeriodActive({
                ...sessionStore.period,
                habilitado: false,
                periodo_abierto: false,
            })
        }
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener datos del periodo:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const [loadingItems, callToFetchItems] = useFetchAndLoad()
const getData = () => {
    getPeriodData()
    const fetch = async () => await callToFetchItems(getRecordsService(props.filterOae, sessionStore.user.rut))
    const success = (res) => {
        const data = getRecordsAdapter(res)
        items.value = data
        handleItems.value = data
        refreshPagination.value++
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener registros:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const headers = [
    { title: 'Código', sortable: false, key: 'code', class: 'errorBg' },
    { title: 'Nombre del registro', key: 'name', class: 'errorBg' },
    // { title: 'Estándar Ley TD', key: 'digital' },
    { title: 'Nivel digitalización', key: 'level' },
    { title: 'Tipo de registro', key: 'type_record_label' },
    { title: 'Estado', key: 'state' },
    { title: 'Acciones', key: 'actions', sortable: false },
    { title: '', key: 'id' },
]

const getColorState = (state) => {
    if (state == 'Borrado') return 'c_error'
    if (state == 'Completado') return 'c_success'
    if (state == 'Pendiente') return 'c_warning'
}

const filterTable = (column, value) => {
    const labeltypereverse = {
        'Procedimiento FC': 'PA no Trámite',
        'Procedimiento FE': 'PA Trámite',
        'Otras tramitaciones': 'Trámite',
    }

    const index = selectFilters.value.findIndex((obj) => obj.column == column)
    if (value == '') {
        index != -1 && selectFilters.value.splice(index, 1)
    } else {
        if (column === 'type_record_label') {
            index == -1
                ? selectFilters.value.push({
                      column: column,
                      value: labeltypereverse[value],
                  })
                : (selectFilters.value[index].value = labeltypereverse[value])
        } else if (column === 'digital') {
            const booleanValue = value === 'No' ? false : true
            index == -1
                ? selectFilters.value.push({ column: column, value: booleanValue })
                : (selectFilters.value[index].value = booleanValue)
        } else {
            index == -1 ? selectFilters.value.push({ column, value }) : (selectFilters.value[index].value = value)
        }
    }

    handleItems.value = onFilterTable(items.value, {
        textFilter: textFilter.value,
        selectFilters: selectFilters.value,
    })
}

const createNewRecord = () => {
    recordStore.setInfo({ ...recordStore.info, new_record: true, loading: true })
    router.push('/records/type')
}

const sortBy = ref({ key: 'name', order: 'asc' })
const toggleSorted = (data) => {
    if (data.sortable) {
        if (data.key != sortBy.value.key) {
            sortBy.value = { key: data.key, order: 'asc' }
        } else {
            sortBy.value.order = sortBy.value.order == 'asc' ? 'desc' : sortBy.value.order == 'desc' ? '' : 'asc'
        }
    }
}

const renderTable = ref(0)

const labeltype = {
    'PA no Trámite': 'Procedimiento FC',
    'PA Trámite': 'Procedimiento FE',
    Trámite: 'Otras tramitaciones',
}
</script>

<template>
    <v-row>
        <v-col class="py-0 mb-2">
            <v-text-field
                class="table-search-input my-2 font-weight-medium"
                v-model="textFilter"
                @update:modelValue="filterTable"
                color="c_primary"
                base-color="darkText"
                hide-details
                clearable
                rounded="false"
                density="comfortable"
                clear-icon="mdi:mdi-close"
                append-inner-icon="mdi:mdi-magnify"
                variant="outlined"
                :outlined="true"
                label="Ingresa el código o nombre de registro"
            ></v-text-field>
        </v-col>
    </v-row>
    <v-expand-transition>
        <v-row v-show="showAdvancedFilters" class="px-0 ma-0 mt-2 justify-space-between">
            <v-col cols="auto" sm="12" md="4" class="pl-0">
                <InputsSelect
                    class="mt-2"
                    :name="'digital'"
                    :event="filterTable"
                    :label="'Estándar Ley TD'"
                    :columnValue="'name'"
                    :items="getSelectOptions(items, 'digital')"
                    :hideDetails="true"
                    :style="'max-width: 100%'"
                    :labelBold="false"
                ></InputsSelect>
            </v-col>
            <v-col cols="auto" sm="12" md="4">
                <InputsSelect
                    class="mt-2"
                    :name="'level'"
                    :event="filterTable"
                    :label="'Nivel de digitalización'"
                    :items="getSelectOptions(items, 'level')"
                    :columnValue="'name'"
                    :hideDetails="true"
                    :style="'max-width: 100%'"
                    :labelBold="false"
                ></InputsSelect>
            </v-col>
            <v-col cols="auto" sm="12" md="4" class="pr-0">
                <InputsSelect
                    class="mt-2"
                    :name="'type_record_label'"
                    :event="filterTable"
                    :label="'Tipo de registro'"
                    :columnValue="'name'"
                    :items="getSelectOptions(items, 'type_record_label')"
                    :hideDetails="true"
                    :style="'max-width: 100%'"
                    :labelBold="false"
                ></InputsSelect>
            </v-col>
            <v-col cols="auto" sm="12" md="4" class="pl-0">
                <InputsSelect
                    class="mt-"
                    :name="'state'"
                    :event="filterTable"
                    :label="'Estado'"
                    :columnValue="'name'"
                    :items="getSelectOptions(items, 'state')"
                    :hideDetails="true"
                    :style="'max-width: 100%'"
                    :labelBold="false"
                ></InputsSelect>
            </v-col>
        </v-row>
    </v-expand-transition>
    <v-expand-transition>
        <v-row v-show="!loadingItems" class="my-0 mt-2">
            <v-col class="py-0 px-7" sm="12">
                <InputsBtnTerciary
                    v-if="!showAdvancedFilters"
                    :event="
                        () => {
                            showAdvancedFilters = true
                        }
                    "
                    :type="'c_terciary'"
                    :icon="'ion:filter-sharp'"
                    >Filtros avanzados</InputsBtnTerciary
                >
                <InputsBtnTerciary
                    v-if="showAdvancedFilters"
                    :event="
                        () => {
                            showAdvancedFilters = false
                        }
                    "
                    :type="'c_terciary'"
                    :icon="'material-symbols:filter-list-off'"
                    >Ocultar filtros
                </InputsBtnTerciary>
            </v-col>
        </v-row>
    </v-expand-transition>
    <v-row>
        <v-col>
            <p v-show="!loading" style="text-align: end">
                Mostrando {{ (numPage - 1) * itemsPerPage + 1 }} -
                {{ numPage * itemsPerPage > handleItems.length ? handleItems.length : numPage * itemsPerPage }}
                de
                {{ handleItems.length }}
            </p>
        </v-col>
    </v-row>
    <v-row v-show="items.length" class="mb-5">
        <v-col>
            <v-data-table
                :style="'font-size: ' + (sessionStore.size + 16) + 'px'"
                :headers="headers"
                :sort-by="sortBy"
                v-model:page="numPage"
                :items="handleItems"
                color="c_primary"
                :items-per-page="itemsPerPage"
                class="elevation-0 text-text"
                :key="renderTable"
                no-data-text="No hay datos disponibles"
            >
                <template v-slot:headers="{ columns }">
                    <tr :class="'text-white'">
                        <template v-for="column in columns" :key="column.key">
                            <td
                                v-if="
                                    column.key != 'id' &&
                                    column.key != 'type_record' &&
                                    column.key != 'updated_at' &&
                                    column.key != 'created_at'
                                "
                                :style="'background-color: var(--tableHeader) !important'"
                            >
                                <span
                                    :class="column.key == 'actions' ? ' inline-flex items-center justify-center' : ''"
                                    class="mr-2 cursor-pointer"
                                    @click="toggleSorted(column)"
                                >
                                    {{ column.title }}
                                </span>

                                <template v-if="column.sortable && sortBy.key == column.key">
                                    <i
                                        v-if="sortBy.order == 'desc'"
                                        class="fas fa-arrow-down v-icon notranslate v-theme--lightTheme v-icon--size-default v-data-table-header__sort-icon"
                                        aria-hidden="true"
                                    ></i>
                                    <i
                                        v-if="sortBy.order == 'asc'"
                                        class="fas fa-arrow-up v-icon notranslate v-theme--lightTheme v-icon--size-default v-data-table-header__sort-icon"
                                        aria-hidden="true"
                                    ></i>
                                </template>
                            </td>
                        </template>
                    </tr>
                </template>

                <template v-slot:item.code="{ item }">
                    <div>
                        {{ item.columns.code || '' }}
                    </div>
                </template>
                <template v-slot:item.name="{ item }">
                    {{ item.columns.name || '--' }}
                </template>
                <template v-slot:item.digital="{ item }">
                    <p v-if="item.columns.digital">
                        <img src="/img/leyTD_icon.jpeg" alt="TD" />
                    </p>
                </template>
                <template v-slot:item.level="{ item }">
                    {{ item.columns.level || '' }}
                </template>
                <template v-slot:item.type_record_label="{ item }">
                    <v-chip :style="'font-size: ' + (sessionStore.size + 16) + 'px'" variant="outlined" color="c_primary">
                        {{ labeltype[item.columns.type_record_label] }}
                    </v-chip>
                </template>
                <template v-slot:item.state="{ item }">
                    <v-chip
                        :style="'font-size: ' + (sessionStore.size + 16) + 'px'"
                        :class="'border-transparent bg-' + getColorState(item.columns.state)"
                    >
                        {{ item.columns.state }}
                    </v-chip>
                </template>
                <template v-slot:item.actions="{ item }">
                    <RecordActionsTable
                        :reloadTable="getData"
                        :status="item.columns.state"
                        :item="item.columns"
                        :habilitado="sessionStore.period?.habilitado"
                    />
                </template>

                <template v-show="false" v-slot:item.updated_at>
                    <div class="hidden"></div>
                </template>
                <template v-show="false" v-slot:item.created_at>
                    <div class="hidden"></div>
                </template>
                <template v-show="false" v-slot:item.id>
                    <div class="hidden"></div>
                </template>
                <template v-show="false" v-slot:item.type_record>
                    <div class="hidden"></div>
                </template>

                <template v-slot:bottom>
                    <v-row v-show="handleItems.length >= 5" class="mt-5">
                        <v-col></v-col>
                        <v-col cols="auto" class="inline-flex items-center gap-10" align-self="end">
                            <TextsTextSection>Mostrar</TextsTextSection>
                            <InputsSelect
                                :name="'pagination'"
                                :event="
                                    (name, value) => {
                                        itemsPerPage = parseInt(value)
                                        numPage = 1
                                    }
                                "
                                :value="itemsPerPage.toString()"
                                :columnName="'value'"
                                :columnValue="'value'"
                                :items="[{ value: '50' }, { value: '70' }, { value: '100' }]"
                                :hideDetails="true"
                                :clereable="false"
                                :style="'max-width: 100%'"
                            ></InputsSelect>
                            <p>
                                Mostrando {{ (numPage - 1) * itemsPerPage + 1 }} -
                                {{ numPage * itemsPerPage > handleItems.length ? handleItems.length : numPage * itemsPerPage }}
                                de
                                {{ handleItems.length }}
                            </p>
                            <v-pagination
                                v-show="handleItems.length > itemsPerPage"
                                :key="refreshPagination"
                                class="pagination-page"
                                rounded="0"
                                :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
                                v-model="numPage"
                                :length="pageCount"
                                :total-visible="7"
                            ></v-pagination>
                        </v-col>
                    </v-row>
                </template>
            </v-data-table>
        </v-col>
    </v-row>
    <v-row v-show="!items.length" class="mb-5 mx-0">
        <v-col v-if="!loadingItems" sm="12" class="border py-8" :style="'border-radius: 6px; min-height: 260px'">
            <div class="d-flex justify-center">
                <img src="/img/open_folder.svg" alt="Imagen contenido" />
            </div>
            <div class="d-flex justify-center">
                <v-card-text class="font-bold text-center">Por ahora no tienes registros</v-card-text>
            </div>
            <div class="d-flex justify-center" v-if="sessionStore.profile.profile.policies.includes('create_records')">
                <InputsBtnPrimary
                    v-show="
                        sessionStore.period?.estado == 'En proceso' ||
                        sessionStore.period?.estado == 'Habilitado por la DGD' ||
                        sessionStore.period?.estado == 'Rechazado por la autoridad' ||
                        sessionStore.profile?.profile?.name == 'administrador'
                    "
                    :event="createNewRecord"
                    icon="gridicons:add-outline"
                    >Crear registro</InputsBtnPrimary
                >
                <InputsBtnPrimaryDisabled
                    v-show="
                        sessionStore.period?.estado != 'En proceso' &&
                        sessionStore.period?.estado != 'Habilitado por la DGD' &&
                        sessionStore.period?.estado != 'Rechazado por la autoridad' &&
                        sessionStore.profile?.profile?.name != 'administrador'
                    "
                    icon="gridicons:add-outline"
                >
                    Crear registro
                </InputsBtnPrimaryDisabled>
            </div>
        </v-col>
        <v-col v-if="loadingItems" sm="12" class="border py-8" :style="'border-radius: 6px; min-height: 180px'">
            <div class="flex justify-center items-center h-100">
                <v-progress-circular indeterminate color="c_primary"></v-progress-circular>
            </div>
        </v-col>
    </v-row>
</template>

<style lang="scss">
@use './settings';

.table-search-input i {
    display: none;
}

.table-search-input .v-field__outline {
    --v-field-border-width: 2px;
    --v-field-border-opacity: 1;
}

.table-search-input .v-field__outline__start,
.table-search-input .v-field__outline__end,
.pagination-select .v-field__outline__start,
.pagination-select .v-field__outline__end {
    border-radius: 0 0 0 0 !important;
}

.table-search-input.v-text-field--is-focused .v-text-field__outline {
    border-color: blue !important;
}

/* Estilo para el borde cuando no está activo (inactivo) */
.table-search-input .v-text-field__outline {
    border-color: gray !important;
}

.table-search-input .v-icon {
    color: var(--primary);
    opacity: 1;
}

.pagination-select .v-field__outline {
    --v-field-border-opacity: 1;
}

.pagination-page .v-pagination__item.v-pagination__item--is-active {
    background-color: var(--primary);
    color: white;
}

.pagination-page .v-pagination__item {
    color: var(--primary);
    border-bottom: 1px solid var(--primary);
}

.v-data-table__td.v-data-table-column--align-start:has(> .hidden) {
    padding: 0 !important;
    margin: 0 Im !important;
}

.v-table__wrapper {
    overflow: hidden;
}

th.v-data-table__td {
    background-color: var(--primary) !important;
    color: white !important;
}
.v-icon--size-default {
    font-size: calc(var(--v-icon-size-multiplier) * 1em);
}
</style>
