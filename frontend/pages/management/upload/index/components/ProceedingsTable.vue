<script setup>
import { Icon } from '@iconify/vue'
import moment from '~/utils/customMoment'
import { VDataTable } from 'vuetify/labs/VDataTable'
import { getUploadsService } from '~/services/upload/getUploads.service'
import { useRouter } from '#imports'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'

const sessionStore = useSessionStore()
const router = useRouter()
const [loading, callToFetch] = useFetchAndLoad()

// Data
const items = ref([])
const handleItems = ref([])

//Filters
const textFilter = ref('')
const selectFilters = ref([])

//Pagination
const itemsPerPage = ref(5)
const numPage = ref(1)
const refresh = ref(0)

const mock_data = [
    {
        archivo: 'carga_masiva.xls',
        institucion: 'Instituto de Salud Pública de Chile',
        usuario: 'Juan Perez Gonzalez',
        fecha: '14-04-2022',
    },
    {
        archivo: 'carga_masiva.xls',
        institucion: 'Instituto de Salud Pública de Chile',
        usuario: 'Luis Perez Gonzalez',
        fecha: '14-04-2022',
    },
]

onMounted(() => {
    getData()
    sessionStore.setContent('proceedings')
})

const pageCount = computed(() => {
    return Math.ceil(handleItems.value.length / itemsPerPage.value)
})

const getData = () => {
    const fetch = async () => await callToFetch(getUploadsService())
    const success = (data) => {
        //const formatData = data
        const formatData = data.filter((item) => item.modulo == 'caracterizacion')
        items.value = formatData
        handleItems.value = formatData
        refresh.value++
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener registros:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const createUpload = () => {
    router.push('/management/upload/newproceeding')
}

const headers = [
    { title: 'Archivo', align: 'start', sortable: true, key: 'archivo' },

    { title: 'Usuario', sortable: true, key: 'usuario' },
    { title: 'Fecha', sortable: true, key: 'fecha' },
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

<template style="display: flex; justify-content: center">
    <v-col cols="auto" class="px-0 py-0" style="display: flex; justify-content: flex-end; margin-bottom: 16px">
        <InputsBtnPrimary :icon="'gridicons:add-outline'" :event="createUpload"> Cargar procedimiento </InputsBtnPrimary>
    </v-col>
    <v-col class="px-0 py-0">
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
    <v-row>
        <v-col>
            <p v-show="!loading" style="text-align: end">
                Mostrando {{ (numPage - 1) * itemsPerPage + 1 }} -
                {{ numPage * itemsPerPage > handleItems.length ? handleItems.length : numPage * itemsPerPage }}
                de {{ handleItems.length }}
            </p>
        </v-col>
    </v-row>
    <v-row>
        <v-col class="px-0 py-0" v-show="!loading">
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
                            <td v-if="column.key != 'id'" :style="'background-color: var(--tableHeader) !important'">
                                <span class="mr-2 cursor-pointer" @click="() => toggleSort(column)">{{ column.title }}</span>
                                <template v-if="isSorted(column)">
                                    <Icon icon="mi:sort"></Icon>
                                </template>
                            </td>
                        </template>
                    </tr>
                </template>

                <template v-slot:item.fecha="{ item }">
                    {{ moment(new Date(item.columns.fecha), 'DD-MM-YYYY').format('DD-MM-YYYY') || '--' }}
                </template>

                <template v-slot:bottom>
                    <v-row class="mt-2">
                        <v-col></v-col>
                        <v-col cols="auto" class="inline-flex items-center gap-10" align-self="end">
                            <TextsTextSection>Mostrar</TextsTextSection>
                            <v-select
                                :model-value="itemsPerPage"
                                class="pa-2 pagination-select"
                                :items="[5, 10, 15, 25, 50]"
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
    <v-row v-show="loading" class="mb-5 mx-0 px-3 py-0">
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
</style>
