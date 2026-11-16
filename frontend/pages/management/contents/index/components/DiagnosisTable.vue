<script setup>
import DataTable from '~/components/management/DataTable.vue'
import DiagnosisActionsTable from './DiagnosisActionsTable.vue'
import { getDiagnosisService } from '~/services/contents/getDiagnosis.service'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'

const sessionStore = useSessionStore()
const [loading, callToFetch] = useFetchAndLoad()
const items = ref([])

const headers = [
    { title: 'Estándar', sortable: true, key: 'estandar' },
    { title: 'Recomendación', sortable: true, key: 'recomendacion' },
    { title: 'Acciones', key: 'actions', sortable: false },
    { title: 'id', key: 'id', sortable: false },
]

onMounted(() => {
    getData()
    sessionStore.setContent('one')
})

const getData = () => {
    const fetch = async () => await callToFetch(getDiagnosisService())
    const success = (data) => {
        items.value = data.data
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido obtener registros de usuarios:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const resumeRecomen = (str) => {
    let string = str.slice(0, 500)
    if (str.length > 500) string += '...'
    return string
}
</script>

<template>
    <DataTable
        :items="items"
        :headers="headers"
        :loading="loading"
        :hiddenColumns="['id']"
        :pageSizes="[10, 25, 50, 100]"
        :initialSortBy="[{ key: 'last_update', order: 'desc' }]"
        searchLabel="Busca por título , fecha , data o ID"
    >
        <template #item.estandar="{ item }">
            {{ item.columns?.estandar || '--' }}
        </template>
        <template #item.recomendacion="{ item }">
            {{ resumeRecomen(item.columns?.recomendacion) || '--' }}
        </template>
        <template #item.actions="{ item }">
            <DiagnosisActionsTable :reloadTable="getData" :item="item.columns" />
        </template>
    </DataTable>
</template>
