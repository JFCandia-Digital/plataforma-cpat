<script setup>
import { Icon } from '@iconify/vue'
import moment from '~/utils/customMoment'
import { VDataTable } from 'vuetify/labs/VDataTable'
import { getUsersService } from '~/services/users/getUsers.service'
import ResourceActionsTable from './ResourceActionsTable.vue'
import { getResourcesService } from '~/services/resources/resources.service'
import { getResourceAdapter } from '~/adapters/resources/getResource.adapter'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'
import { getSelectOptions, onFilterTable } from '~~/utils/table.utility'

const sessionStore = useSessionStore()
const router = useRouter()
const showAdvancedFilters = ref(false)

const [loading, callToFetch] = useFetchAndLoad()

// Data
const items = ref([])
const handleItems = ref([])
const deleteUserDialog = ref(false)
const selectedUser = ref(null)

//Filters
const textFilter = ref('')
const selectFilters = ref([])

//Pagination
const itemsPerPage = ref(10)
const numPage = ref(1)
const refresh = ref(0)

const createNewResource = () => {
    router.push('/management/contents/newcontent/')
    sessionStore.setRoute('/management/contents/newcontent/')
}

onMounted(() => {
    getData()
    sessionStore.setContent('three')
})

const pageCount = computed(() => {
    if (handleItems.value) {
        return Math.ceil(handleItems.value.length / itemsPerPage.value)
    }
})

const getData = () => {
    const fetch = async () => await callToFetch(getResourcesService())
    const success = (data) => {
        const formatData = getResourceAdapter(data)

        items.value = formatData
        handleItems.value = formatData
        refresh.value++
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener registros de usuarios:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const headers = [
    { title: '', sortable: false, key: 'id' },
    { title: 'Nombre de recurso', sortable: true, key: 'title' },
    { title: 'Última Actualizacion', sortable: true, key: 'fecha_actualizacion' },
    { title: 'Fecha de publicación', sortable: true, key: 'date_formated' },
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
    <v-row justify="end" v-show="!loading" class="ma-0">
        <InputsBtnPrimary :icon="'gridicons:add-outline'" :event="createNewResource">Crear recurso</InputsBtnPrimary>
    </v-row>
    <v-row>
        <v-col class="px-3 py-0">
            <v-text-field
                class="table-search-input my-2"
                v-model="textFilter"
                @update:modelValue="filterTable"
                color="c_primary"
                hide-detail
                base-color="darkText"
                clearable
                rounded="false"
                density="comfortable"
                clear-icon="mdi:mdi-close"
                append-inner-icon="mdi:mdi-magnify"
                label="Busca por título , fecha , data o ID"
                variant="outlined"
                :outlined="true"
            ></v-text-field>
        </v-col>
    </v-row>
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

    <v-row v-show="!loading">
        <v-col class="px-3 py-0">
            <!-- v-model:sort-by="sortColumn" -->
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
                            <td :style="'background-color: var(--tableHeader) !important'">
                                <span
                                    class="mr-2 cursor-pointer w-100"
                                    :class="column.key == 'actions' ? ' inline-flex items-center justify-center' : ''"
                                    @click="() => toggleSort(column)"
                                >
                                    {{ column.title }}
                                </span>
                                <template v-if="isSorted(column)">
                                    <Icon icon="mi:sort"></Icon>
                                </template>
                            </td>
                        </template>
                    </tr>
                </template>

                <template v-slot:item.id="{ item }">
                    <!-- {{ item.columns?.id || '--' }} -->
                </template>

                <template v-slot:item.doc_title="{ item }">
                    {{ item.columns?.doc_title || '--' }}
                </template>

                <template v-slot:item.date_formated="{ item }">
                    {{ item.columns?.date_formated || '--' }}
                </template>

                <template v-slot:item.fecha_actualizacion="{ item }">
                    <!-- {{ item.columns?.fecha_actualizacion || '--' }}  -->
                    {{ moment(item.columns?.fecha_actualizacion).format('DD-MM-YYYY, HH:mm') || '--' }}
                </template>

                <template v-slot:item.actions="{ item }">
                    <ResourceActionsTable :reloadTable="getData" :item="item.columns" />
                </template>

                <!-- <template v-show="false" v-slot:item.fecha_actualizacion><div class="hidden"></div></template> -->
                <template v-slot:bottom>
                    <v-row class="mt-2 mb-2">
                        <v-col></v-col>
                        <v-col cols="auto" class="inline-flex items-center gap-10" align-self="end">
                            <TextsTextSection>Mostrar</TextsTextSection>
                            <v-select
                                :model-value="itemsPerPage"
                                class="pa-2 pagination-select"
                                :items="[10, 25, 50, 100]"
                                density="compact"
                                hide-details
                                variant="outlined"
                                menu-icon="mdi:mdi-chevron-down"
                                no-data-text="No hay registros"
                                @update:model-value="((itemsPerPage = parseInt($event, 10)), (numPage = 1), refresh++)"
                            ></v-select>
                            <p>
                                Mostrando {{ (numPage - 1) * itemsPerPage + 1 }} -
                                {{ numPage * itemsPerPage > handleItems.length ? handleItems.length : numPage * itemsPerPage }}
                                de
                                {{ handleItems.length }}
                            </p>
                            <v-pagination
                                :key="refresh"
                                class="pagination-page"
                                rounded="0"
                                density="compact"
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
    <v-row v-show="!items.length" class="mb-5 mx-0 px-3 py-0">
        <v-col v-if="loading" sm="12" class="border py-8" :style="'border-radius: 6px; min-height: 180px'">
            <div class="flex justify-center items-center h-100">
                <v-progress-circular indeterminate color="c_primary"></v-progress-circular>
            </div>
        </v-col>
    </v-row>
</template>

<style lang="scss">
@use './settings';

.table-search-input .v-field__outline {
    --v-field-border-width: 2px;
    --v-field-border-opacity: 1;
}

.table-search-input .v-field__outline__start,
.table-search-input .v-field__outline__end,
.filter-select .v-field__outline__start,
.filter-select .v-field__outline__end,
.pagination-select .v-field__outline__start,
.pagination-select .v-field__outline__end {
    border-radius: 0 0 0 0 !important;
}

.table-search-input .v-icon {
    color: var(--primary);
    opacity: 1;
}

.pagination-select .v-field__outline {
    /*     --v-field-border-width: 1px !important;
 */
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

.avatar {
    display: flex;
    justify-content: center;
    align-items: center;
    width: 24px;
    height: 24px;
    background-color: #bfeeff;
    color: #00135a;
    font-size: 12px;
    font-weight: 700;
    border-radius: 50%;
    margin: 0 8px 0 0;
}

.v-table__wrapper {
    overflow: hidden;
}

.v-data-table__td.v-data-table-column--align-start:has(> .hidden) {
    padding: 0 !important;
    margin: 0 Im !important;
}
</style>
