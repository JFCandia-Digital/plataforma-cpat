<script setup>
import DataTable from '~/components/management/DataTable.vue'
import InstructionActionsTable from './InstructionActionsTable.vue'
import { getInstructionsService } from '~/services/contents/getInstructions.service'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'

const sessionStore = useSessionStore()
const [loading, callToFetch] = useFetchAndLoad()
const items = ref([])

const headers = [
    { title: 'Módulos', sortable: true, key: 'module' },
    { title: 'Secciones', sortable: true, key: 'section' },
    { title: 'Título', sortable: true, key: 'title' },
    { title: 'Mostrar', sortable: true, key: 'is_active' },
    { title: 'Acciones', key: 'actions', sortable: false },
    { title: 'id', key: 'id', sortable: false },
    { title: 'last_update', key: 'last_update', sortable: true },
]

onMounted(() => {
    getData()
    sessionStore.setContent('one')
})

const getData = () => {
    const fetch = async () => await callToFetch(getInstructionsService())
    const success = (data) => {
        items.value = data.items
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido obtener registros de usuarios:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <DataTable
        :items="items"
        :headers="headers"
        :loading="loading"
        :hiddenColumns="['id', 'last_update']"
        :pageSizes="[10, 25, 50, 100]"
        :initialSortBy="[{ key: 'last_update', order: 'desc' }]"
        searchLabel="Busca por título , fecha , data o ID"
    >
        <template #item.module="{ item }">
            {{ item.columns?.module || '--' }}
        </template>
        <template #item.section="{ item }">
            {{ item.columns?.section || '--' }}
        </template>
        <template #item.title="{ item }">
            {{ item.columns?.title || '--' }}
        </template>
        <template #item.is_active="{ item }">
            {{ item.columns?.is_active ? 'Si' : 'No' }}
        </template>
        <template #item.actions="{ item }">
            <InstructionActionsTable :reloadTable="getData" :item="item.columns" />
        </template>
    </DataTable>
</template>
