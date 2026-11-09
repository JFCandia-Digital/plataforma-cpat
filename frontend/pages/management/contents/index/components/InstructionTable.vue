<script setup>
import { Icon } from '@iconify/vue'
import { VDataTable } from 'vuetify/labs/VDataTable'
import { getUsersService } from '~/services/users/getUsers.service'
import InstructionActionsTable from './InstructionActionsTable.vue'
import { getInstructionsService } from '~/services/contents/getInstructions.service'
import { getUsersAdapter } from '~/adapters/users/getUsers.adapter'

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
const loading_spin = ref(true)
const deleteUserDialog = ref(false)
const selectedUser = ref(null)

//Filters
const textFilter = ref('')
const selectFilters = ref([])

//Pagination
const itemsPerPage = ref(10)
const numPage = ref(1)
const refresh = ref(0)

const mock_data = [
    {
        modulo: 'Usuarios y perfiles',
        seccion: 'Usuarios y perfiles',
        titulo: 'Pantallas de equipo de trabajo',
        mostrar: 'Si',
        contenido: 'Lorem ipsum dolor sit amet conecteour amet lorem ipsum dolor sit amet conecteour amet',
    },
    {
        modulo: 'Registro de instituciones',
        seccion: 'Registro de instituciones',
        titulo: 'Lorem ipsum dolor sit amet conecteour amet',
        mostrar: 'Si',
        contenido: 'Lorem ipsum dolor sit amet conecteour amet lorem ipsum dolor sit amet conecteour amet',
    },
]
const createNewResource = () => {
    router.push('/management/contents/newinstruction/')
    sessionStore.setRoute('/management/contents/newinstruction/')
}

onMounted(() => {
    getData()
    sessionStore.setContent('one')
})

const pageCount = computed(() => {
    if (handleItems.value) {
        return Math.ceil(handleItems?.value.length / itemsPerPage.value)
    }
})

const getData = () => {
    const fetch = async () => await callToFetch(getInstructionsService())
    const success = (data) => {
        const formatData = data.items

        items.value = formatData
        handleItems.value = formatData
        refresh.value++
        loading_spin.value = false
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener registros de usuarios:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const headers = [
    { title: 'Módulos', sortable: true, key: 'module' },
    { title: 'Secciones', sortable: true, key: 'section' },
    { title: 'Título', sortable: true, key: 'title' },
    { title: 'Mostrar', sortable: true, key: 'is_active' },
    { title: 'Acciones', key: 'actions', sortable: false },
    { title: 'id', key: 'id', sortable: false },
    { title: 'last_update', key: 'last_update', sortable: true },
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

const sortColumn = ref([
    {
        key: 'last_update',
        order: 'desc',
    },
])
</script>

<template>
    <v-row>
        <v-col class="px-3">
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
                de {{ handleItems.length }}
            </p>
        </v-col>
    </v-row>
    <v-row v-show="!loading_spin">
        <v-col class="px-3 py-0">
            <v-data-table
                v-model:sort-by="sortColumn"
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
                            <td
                                v-if="column.key != 'id' && column.key != 'last_update'"
                                :style="'background-color: var(--tableHeader) !important'"
                            >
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

                <template v-slot:item.module="{ item }">
                    {{ item.columns?.module || '--' }}
                </template>

                <template v-slot:item.section="{ item }">
                    {{ item.columns?.section || '--' }}
                </template>

                <template v-slot:item.title="{ item }">
                    {{ item.columns?.title || '--' }}
                </template>

                <template v-slot:item.is_active="{ item }">
                    {{ item.columns?.is_active ? 'Si' : 'No' }}
                </template>

                <template v-slot:item.actions="{ item }">
                    <InstructionActionsTable :reloadTable="getData" :item="item.columns" />
                </template>

                <template v-show="false" v-slot:item.id><div class="hidden"></div></template>
                <template v-show="false" v-slot:item.last_update><div class="hidden"></div></template>
                <template v-slot:bottom>
                    <v-row class="mt-3 mb-2">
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
                                de {{ handleItems.length }}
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
    <v-row v-show="!items?.length" class="mb-5 mx-0">
        <v-col v-if="loading_spin" sm="12" class="border py-8" :style="'border-radius: 6px; min-height: 180px'">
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

.table-search-input .v-label {
    font-weight: 400;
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
