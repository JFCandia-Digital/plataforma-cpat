<script setup>
import DataTable from '~/components/management/DataTable.vue'
import {
    getScheduledTasksService,
    getCheckHistoricalScheduledTaskService,
    getCheckNightlyScheduledTaskService,
} from '~/services/scheduledtasks/getScheduledTasks.service'
import { postSchedulinHistoricalTasks, postSchedulingNightlyTask } from '~/services/scheduledtasks/postScheduledTasks.service'
import { getScheduledTasksAdapter } from '~/adapters/scheduledtasks/getScheduledTasks.adapter'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useAlertsStore } from '~/stores/alerts.store'
import { onFilterTableInstitution } from '~~/utils/table.utility'
import ScheduledTasksActionsTable from './ScheduledTasksActionsTable.vue'
import moment from '~/utils/customMoment'

const alertsStore = useAlertsStore()
const [loading, callToFetch] = useFetchAndLoad()

const items = ref([])
const btnDisabled = ref(false)
const btnNocturnaDisabled = ref(false)

const headers = [
    { title: 'Id tarea', align: 'start', sortable: true, key: 'id' },
    { title: 'Nombre', sortable: true, key: 'nombre_script' },
    { title: 'Fecha creación', sortable: true, key: 'fecha_creacion' },
    { title: 'Fecha ejecución programada', sortable: true, key: 'fecha_evento' },
    { title: 'Estado', sortable: true, key: 'estado' },
    { title: 'Acciones', key: 'actions', sortable: false },
]

onMounted(() => {
    getData()
})

const getData = () => {
    const fetch = async () => await callToFetch(getScheduledTasksService())
    const success = (data) => {
        items.value = getScheduledTasksAdapter(data.data)
        btnDisabled.value = false
        checkHistoryTasks()
        checkNightlyTask()
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido obtener registros de las tareas programadas:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

// Programa una tarea y recarga la tabla. `reenable`: vuelve a habilitar el botón al terminar bien.
const scheduleTask = (service, disabledRef, { ok, error, reenable = false }) => {
    disabledRef.value = true
    const fetch = async () => await callToFetch(service())
    const success = () => {
        getData()
        if (reenable) disabledRef.value = false
        alertsStore.setAlert({ type: 'success', text: ok })
    }
    const failed = (err) => {
        disabledRef.value = false
        alertsStore.setAlert({ type: 'failed', text: error })
        throw new Error(`ERROR: ${error}:: ` + err)
    }
    useAsync(fetch, success, failed, () => {})
}

// Deshabilita el botón si ya existe una tarea de ese tipo.
const checkTask = (service, disabledRef) => {
    const fetch = async () => await callToFetch(service())
    const success = (data) => {
        disabledRef.value = !!data.existe_tarea
    }
    const failed = (err) => {
        disabledRef.value = false
        throw new Error('ERROR: No se han podido obtener registros:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const schedulinHistoricalTasks = () =>
    scheduleTask(postSchedulinHistoricalTasks, btnDisabled, {
        ok: 'Historico programado con éxito',
        error: 'Ha habido un error al programar tarea historico',
    })

const schedulingNightlyTask = () =>
    scheduleTask(postSchedulingNightlyTask, btnNocturnaDisabled, {
        ok: 'Tarea nocturna programada con éxito',
        error: 'Ha habido un error al programar la tarea nocturna',
        reenable: true,
    })

const checkHistoryTasks = () => checkTask(getCheckHistoricalScheduledTaskService, btnDisabled)
const checkNightlyTask = () => checkTask(getCheckNightlyScheduledTaskService, btnNocturnaDisabled)
</script>

<template>
    <DataTable :items="items" :headers="headers" :loading="loading" :filterFn="onFilterTableInstitution" searchLabel="Busca id">
        <template #toolbar>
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
        </template>
        <template #item.fecha_creacion="{ item }">
            <div>{{ moment.utc(item.columns.fecha_creacion).format('DD-MM-YYYY HH:mm') }}</div>
        </template>
        <template #item.fecha_evento="{ item }">
            <div>{{ moment.utc(item.columns.fecha_evento).format('DD-MM-YYYY HH:mm') }}</div>
        </template>
        <template #item.actions="{ item }">
            <ScheduledTasksActionsTable :reloadTable="getData" :item="item.columns" />
        </template>
    </DataTable>
</template>
