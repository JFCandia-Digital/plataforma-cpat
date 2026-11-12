<script setup>
import { Icon } from '@iconify/vue'
import { VDataTable } from 'vuetify/labs/VDataTable'
import { getPeriodsAdapter } from '~/adapters/periods/getPeriods.adapter'
import { getPeriodsService } from '~/services/periods/getPeriods.service'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'
import { onFilterTable } from '~~/utils/table.utility'
import moment from '~/utils/customMoment'

const props = defineProps({
    // Componente de acciones de cada fila; recibe :item y :reloadTable
    actionsComponent: { type: Object, required: true },
    // Nombre en plural para el mensaje de error ("periodos", "procesos")
    entityLabel: { type: String, default: 'periodos' },
    startDateTitle: { type: String, default: 'Fecha inicial' },
})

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
const itemsPerPage = ref(10)
const numPage = ref(1)
const refreshPagination = ref(0)

onMounted(() => {
    getData()
})

const pageCount = computed(() => {
    return Math.ceil(handleItems.value.length / itemsPerPage.value)
})

const [loadingItems, callToFetchItems] = useFetchAndLoad()
const getData = () => {
    const fetch = async () => await callToFetchItems(getPeriodsService(sessionStore.profile.oae_id, sessionStore.user.rut))
    const success = (res) => {
        const data = getPeriodsAdapter(res.Items)
        items.value = data
        handleItems.value = data
        refreshPagination.value++
    }
    const failed = (err) => {
        throw `ERROR: No se han podido obtener ${props.entityLabel}:: ` + err
    }
    useAsync(fetch, success, failed, () => {})
}

const headers = [
    {
        title: 'id',
        align: 'start',
        key: 'id',
    },
    { title: 'Periodo', key: 'periodo' },
    { title: props.startDateTitle, key: 'fecha_inicial' },
    { title: 'Fecha fin', key: 'fecha_final' },
    { title: 'Acciones', key: 'actions', sortable: false },
]

const filterTable = (column, value) => {
    const index = selectFilters.value.findIndex((obj) => obj.column == column)
    if (value == '') {
        index != -1 && selectFilters.value.splice(index, 1)
    } else {
        index == -1 ? selectFilters.value.push({ column, value }) : (selectFilters.value[index].value = value)
    }

    handleItems.value = onFilterTable(items.value, {
        textFilter: textFilter.value,
        selectFilters: selectFilters.value,
    })
}
</script>

<template>
    <v-row>
        <v-col class="px-3 py-0 mb-2">
            <v-text-field
                class="table-search-input my-2"
                v-model="textFilter"
                @update:modelValue="filterTable"
                color="c_primary"
                hide-details
                base-color="darkText"
                clearable
                rounded="false"
                density="comfortable"
                clear-icon="mdi:mdi-close"
                append-inner-icon="mdi:mdi-magnify"
                variant="outlined"
                :outlined="true"
                label="Ingresa nombre del periodo"
            ></v-text-field>
        </v-col>
    </v-row>
    <v-row>
        <v-col>
            <p v-show="!loading" style="text-align: end">
                Mostrando {{ (numPage - 1) * itemsPerPage + 1 }} -
                {{ numPage * itemsPerPage > handleItems.length ? handleItems.length : numPage * itemsPerPage }}
                de {{ handleItems.length }}
            </p>
        </v-col>
    </v-row>
    <v-row v-show="items.length" class="mb-5">
        <v-col class="px-3 py-0">
            <v-data-table
                :style="'font-size: ' + (sessionStore.size + 16) + 'px'"
                :headers="headers"
                v-model:page="numPage"
                :items="handleItems"
                color="c_primary"
                :items-per-page="itemsPerPage"
                class="elevation-0 text-text"
                no-data-text="No hay datos disponibles"
            >
                <template v-slot:headers="{ columns, isSorted, toggleSort }">
                    <tr :class="'text-white'">
                        <template v-for="column in columns" :key="column.key">
                            <td :class="column.key" :style="'background-color: var(--tableHeader) !important'">
                                <span class="mr-2 cursor-pointer" @click="() => toggleSort(column)">{{ column.title }}</span>
                                <template v-if="isSorted(column)">
                                    <Icon icon="mi:sort"></Icon>
                                </template>
                            </td>
                        </template>
                    </tr>
                </template>
                <template v-slot:item.id="{ item }">
                    {{ item.columns.id }}
                </template>
                <template v-slot:item.periodo="{ item }">
                    {{ item.columns.periodo || '--' }}
                </template>
                <template v-slot:item.fecha_inicial="{ item }">
                    {{ customMoment.utc(item.columns.fecha_inicial).format('DD-MM-YYYY HH:mm') || '--' }}
                </template>
                <template v-slot:item.fecha_final="{ item }">
                    {{ customMoment.utc(item.columns.fecha_final).format('DD-MM-YYYY HH:mm') || '--' }}
                </template>
                <template v-slot:item.actions="{ item }">
                    <component :is="actionsComponent" :reloadTable="getData" :item="item.columns" />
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
                                :items="[{ value: '10' }, { value: '15' }, { value: '25' }, { value: '50' }]"
                                :hideDetails="true"
                                :clereable="false"
                                :style="'max-width: 100%'"
                            ></InputsSelect>
                            <p>
                                Mostrando {{ (numPage - 1) * itemsPerPage + 1 }} -
                                {{ numPage * itemsPerPage > handleItems.length ? handleItems.length : numPage * itemsPerPage }}
                                de {{ handleItems.length }}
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
                <img src="/img/open_folder.svg" alt="Imagen de bienvenida" />
            </div>
            <div class="d-flex justify-center">
                <v-card-text class="font-bold text-center">Por ahora no tienes periodos creadas</v-card-text>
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

.actions {
    width: 50px;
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

.table-search-input .v-icon {
    color: var(--primary);
    opacity: 1;
}

.table-search-input .v-label {
    font-style: normal;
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
    margin: 0 !important;
}

.v-table__wrapper {
    overflow: hidden;
}
</style>
