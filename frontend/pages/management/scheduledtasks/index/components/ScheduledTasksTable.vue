<script setup>
import { Icon } from '@iconify/vue'
import { VDataTable } from 'vuetify/labs/VDataTable'
import { getScheduledTasksService } from '~/services/scheduledtasks/getScheduledTasks.service'
import {
    getCheckHistoricalScheduledTaskService,
    getCheckNightlyScheduledTaskService,
} from '~/services/scheduledtasks/getScheduledTasks.service'
import { postSchedulinHistoricalTasks, postSchedulingNightlyTask } from '~/services/scheduledtasks/postScheduledTasks.service'
import { getScheduledTasksAdapter } from '~/adapters/scheduledtasks/getScheduledTasks.adapter'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'
import { useAlertsStore } from '~/stores/alerts.store'
import { getSelectOptions, onFilterTableInstitution } from '~~/utils/table.utility'
import ScheduledTasksActionsTable from './ScheduledTasksActionsTable.vue'
import moment from '~/utils/customMoment'

const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()

const [loading, callToFetch] = useFetchAndLoad()

// Data
const items = ref([])
const handleItems = ref([])
//Filters
const textFilter = ref('')
const selectFilters = ref([])

//Pagination
const itemsPerPage = ref(10)
const numPage = ref(1)
const refresh = ref(0)
const btnDisabled = ref(false)
const btnNocturnaDisabled = ref(false)

onMounted(() => {
    getData()
})

const pageCount = computed(() => {
    return Math.ceil(handleItems.value.length / itemsPerPage.value)
})

const getData = () => {
    const fetch = async () => await callToFetch(getScheduledTasksService())
    const success = (data) => {
        const formatData = getScheduledTasksAdapter(data.data)
        items.value = formatData
        handleItems.value = formatData
        refresh.value++
        btnDisabled.value = false
        checkHistoryTasks()
        checkNightlyTask()
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener registros de las tareas programadas:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const headers = [
    { title: 'Id tarea', align: 'start', sortable: true, key: 'id' },
    { title: 'Nombre', sortable: true, key: 'nombre_script' },
    { title: 'Fecha creación', sortable: true, key: 'fecha_creacion' },
    { title: 'Fecha ejecución programada', sortable: true, key: 'fecha_evento' },
    { title: 'Estado', sortable: true, key: 'estado' },
    { title: 'Acciones', key: 'actions', sortable: false },
]

const filterTable = (column, value) => {
    const index = selectFilters.value.findIndex((obj) => obj.column == column)

    if (value == '') {
        index != -1 && selectFilters.value.splice(index, 1)
    } else {
        index == -1 ? selectFilters.value.push({ column, value }) : (selectFilters.value[index].value = value)
    }

    handleItems.value = onFilterTableInstitution(items.value, {
        textFilter: textFilter.value,
        selectFilters: selectFilters.value,
    })
}

const schedulinHistoricalTasks = () => {
    btnDisabled.value = true
    const fetch = async () => await callToFetch(postSchedulinHistoricalTasks())
    const success = (data) => {
        getData()
        alertsStore.setAlert({
            type: 'success',
            text: 'Historico programado con éxito',
        })
    }
    const failed = (err) => {
        btnDisabled.value = false
        alertsStore.setAlert({
            type: 'failed',
            text: 'Ha habido un error al programar tarea historico',
        })
        throw 'ERROR: No se han podido programar tarea historico:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const checkHistoryTasks = () => {
    const fetch = async () => await callToFetch(getCheckHistoricalScheduledTaskService())
    const success = (data) => {
        btnDisabled.value = data.existe_tarea ? true : false
    }
    const failed = (err) => {
        btnDisabled.value = false
        throw 'ERROR: No se han podido obtener registros:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const schedulingNightlyTask = () => {
    btnNocturnaDisabled.value = true
    const fetch = async () => await callToFetch(postSchedulingNightlyTask())
    const success = (data) => {
        getData()
        btnNocturnaDisabled.value = false
        alertsStore.setAlert({
            type: 'success',
            text: 'Tarea nocturna programada con éxito',
        })
    }
    const failed = (err) => {
        btnNocturnaDisabled.value = false
        alertsStore.setAlert({
            type: 'failed',
            text: 'Ha habido un error al programar la tarea nocturna',
        })
        throw 'ERROR: No se ha podido programar la tarea nocturna:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const checkNightlyTask = () => {
    const fetch = async () => await callToFetch(getCheckNightlyScheduledTaskService())
    const success = (data) => {
        btnNocturnaDisabled.value = data.existe_tarea ? true : false
    }
    const failed = (err) => {
        btnNocturnaDisabled.value = false
        throw 'ERROR: No se han podido obtener registros:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <v-row>
        <v-col class="pa-0 px-3">
            <v-text-field
                class="table-search-input mt-2 mb-5"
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
                label="Busca id"
                variant="outlined"
                :outlined="true"
            ></v-text-field>
        </v-col>
    </v-row>
    <v-row justify="end" class="mr-0 mt-2">
        <!--:event="schedulinHistoricalTasks"-->
        <InputsBtnPrimaryDisabled :disabled="btnDisabled" :icon="'tabler:refresh'" :event="schedulinHistoricalTasks">
            Programar Histórico
        </InputsBtnPrimaryDisabled>
        <InputsBtnPrimaryDisabled
            class="ml-2"
            :disabled="btnNocturnaDisabled"
            :icon="'tabler:moon'"
            :event="schedulingNightlyTask"
        >
            Programar Tarea Nocturna
        </InputsBtnPrimaryDisabled>
    </v-row>
    <v-row>
        <v-col>
            <p v-show="!loading" style="text-align: end; padding: 0px">
                Mostrando {{ (numPage - 1) * itemsPerPage + 1 }} -
                {{ numPage * itemsPerPage > handleItems.length ? handleItems.length : numPage * itemsPerPage }}
                de {{ handleItems.length }}
            </p>
        </v-col>
    </v-row>
    <v-row class="mt-4" v-show="!loading">
        <v-col class="pa-3">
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
                                    :class="column.key == 'actions' ? ' inline-flex items-center justify-center' : ''"
                                    class="mr-2 cursor-pointer"
                                    @click="() => toggleSort(column)"
                                    >{{ column.title }}</span
                                >
                                <template v-if="isSorted(column)">
                                    <Icon icon="mi:sort"></Icon>
                                </template>
                            </td>
                        </template>
                    </tr>
                </template>

                <template v-slot:item.data="{ item }">
                    <div :style="'min-width: 120px'">
                        {{ item.columns.data[2] || '--' }}
                    </div>
                </template>
                <template v-slot:item.fecha_creacion="{ item }">
                    <div>
                        {{ moment.utc(item.columns.fecha_creacion).format('DD-MM-YYYY HH:mm') }}
                    </div>
                </template>

                <template v-slot:item.fecha_evento="{ item }">
                    <div>
                        {{ moment.utc(item.columns.fecha_evento).format('DD-MM-YYYY HH:mm') }}
                    </div>
                </template>

                <template v-slot:item.actions="{ item }">
                    <ScheduledTasksActionsTable :reloadTable="getData" :item="item.columns" />
                </template>
                <template v-slot:bottom>
                    <v-row class="mt-2">
                        <v-col></v-col>
                        <v-col cols="auto" class="inline-flex items-center gap-10" align-self="end">
                            <TextsTextSection>Mostrar</TextsTextSection>
                            <v-select
                                :model-value="itemsPerPage"
                                class="pa-2 pagination-select"
                                :items="[10, 15, 25, 50]"
                                density="compact"
                                hide-details
                                variant="outlined"
                                no-data-text="No hay registros"
                                menu-icon="mdi:mdi-chevron-down"
                                @update:model-value="((itemsPerPage = parseInt($event, 10)), (numPage = 1), refresh++)"
                            ></v-select>
                            <p>
                                Mostrando {{ (numPage - 1) * itemsPerPage + 1 }} -
                                {{ numPage * itemsPerPage > handleItems.length ? handleItems.length : numPage * itemsPerPage }}
                                de {{ handleItems.length }}
                            </p>
                            <v-pagination
                                v-show="handleItems.length > itemsPerPage"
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
    <v-row v-show="!items.length" class="mb-5 mt-7 mx-0">
        <v-col v-if="loading" sm="12" class="border py-8 px-3" :style="'border-radius: 6px; min-height: 180px'">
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

.v-table__wrapper {
    overflow: hidden;
}
</style>
