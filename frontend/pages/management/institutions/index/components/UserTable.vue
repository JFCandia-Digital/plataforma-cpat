<script setup>
import DataTable from '~/components/management/DataTable.vue'
import { getNoInstitutionsService } from '~/services/users/getInstitutions.service'
import { postInstitutionsService } from '~/services/users/postInstitutions.service'
import UserActionsTable from './UserActionsTable.vue'
import { getInstitutionsAdapter } from '~/adapters/users/getInstitutions.adapter'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useAlertsStore } from '~/stores/alerts.store'
import { onFilterTableInstitution } from '~~/utils/table.utility'

const alertsStore = useAlertsStore()
const [loading, callToFetch] = useFetchAndLoad()

const items = ref([])
const loadingOaes = ref(false)

const headers = [
    { title: 'Codigo', align: 'start', sortable: true, key: 'data' },
    { title: 'Institución', sortable: true, key: 'descripcion' },
    { title: 'Ministerio', sortable: true, key: 'padre_descripcion' },
    { title: 'Acciones', key: 'actions', sortable: false },
]

onMounted(() => {
    getData()
})

const getData = () => {
    const fetch = async () => await callToFetch(getNoInstitutionsService())
    const success = (data) => {
        items.value = getInstitutionsAdapter(data.Items)
        loadingOaes.value = false
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido obtener registros de instituciones:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const refreshInstitutions = () => {
    loadingOaes.value = true
    const fetch = async () => await callToFetch(postInstitutionsService())
    const success = () => {
        getData()
        alertsStore.setAlert({
            type: 'success',
            text: 'Instituciones actualizadas exitosamente',
        })
    }
    const failed = (err) => {
        alertsStore.setAlert({
            type: 'failed',
            text: 'Ha habido un error al actualizar las instituciones',
        })
        throw new Error('ERROR: No se han podido obtener registros:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <DataTable
        :items="items"
        :headers="headers"
        :loading="loading"
        :filterFn="onFilterTableInstitution"
        searchLabel="Busca por institución, siglas o ministerio"
    >
        <template #toolbar>
            <InputsBtnPrimary :disabled="loadingOaes" :icon="'tabler:refresh'" :event="refreshInstitutions">
                Actualizar instituciones
            </InputsBtnPrimary>
        </template>
        <template #item.data="{ item }">
            <div :style="'min-width: 120px'">
                {{ item.columns.data[2] || '--' }}
            </div>
        </template>
        <template #item.actions="{ item }">
            <UserActionsTable :reloadTable="getData" :item="item.columns" />
        </template>
    </DataTable>
</template>
