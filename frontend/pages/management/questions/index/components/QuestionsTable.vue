<script setup>
import DataTable from '~/components/management/DataTable.vue'
import { getQuestionsService } from '~/services/questions/getQuestions.service'
import QuestionsActionsTable from './QuestionsActionsTable.vue'
import { getQuestionsAdapter } from '~/adapters/questions/getQuestions.adapter'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useAlertsStore } from '~/stores/alerts.store'
import { onFilterTable } from '~~/utils/table.utility'

const alertsStore = useAlertsStore()
const [loading, callToFetch] = useFetchAndLoad()

const items = ref([])
const loadingOaes = ref(false)

const headers = [
    { title: 'Id', align: 'start', sortable: false, key: 'id_pregunta' },
    { title: 'Pregunta', sortable: true, key: 'pregunta' },
    { title: 'Descripción', sortable: false, key: 'descripcion_api' },
    { title: 'Tooltip Descripción', sortable: false, key: 'tooltip_descripcion' },
    { title: 'Fecha Actualizacion', sortable: false, key: 'fecha_actualizacion' },
    { title: 'Activo', sortable: false, key: 'activo' },
    { title: 'Acciones', key: 'actions', sortable: false },
]

onMounted(() => {
    getData()
})

const getData = () => {
    const fetch = async () => await callToFetch(getQuestionsService())
    const success = (data) => {
        items.value = getQuestionsAdapter(data.Items)
        loadingOaes.value = false
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido obtener registros de preguntas:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const refreshQuestions = () => {
    loadingOaes.value = true
    getData()
}
</script>

<template>
    <DataTable
        :items="items"
        :headers="headers"
        :loading="loading"
        :filterFn="onFilterTable"
        searchLabel="Busca por id, pregunta"
    >
        <template #toolbar>
            <InputsBtnPrimary :disabled="loadingOaes" :icon="'tabler:refresh'" :event="refreshQuestions">
                Actualizar listado preguntas
            </InputsBtnPrimary>
        </template>
        <template #item.data="{ item }">
            <div :style="'min-width: 120px'">
                {{ item.columns.data[2] || '--' }}
            </div>
        </template>
        <template #item.descripcion_api="{ item }">
            <div class="texto-corto" :title="item.columns.descripcion_api">
                {{ item.columns.descripcion_api || '--' }}
            </div>
        </template>
        <template #item.tooltip_descripcion="{ item }">
            <div class="texto-corto" :title="item.columns.tooltip_descripcion">
                {{ item.columns.tooltip_descripcion || '--' }}
            </div>
        </template>
        <template #item.fecha_actualizacion="{ item }">
            {{ item.columns.fecha_actualizacion?.format('DD-MM-YYYY HH:mm') || '--' }}
        </template>
        <template #item.activo="{ item }">
            {{ item.columns.activo ? 'Sí' : 'No' }}
        </template>
        <template #item.actions="{ item }">
            <QuestionsActionsTable :reloadTable="getData" :item="item.columns" />
        </template>
    </DataTable>
</template>
<style scoped>
.texto-corto {
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
    max-width: 300px;
}
</style>
