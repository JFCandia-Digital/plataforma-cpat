<script setup>
import DataTable from '~/components/management/DataTable.vue'
import moment from '~/utils/customMoment'
import ResourceActionsTable from './ResourceActionsTable.vue'
import { getResourcesService } from '~/services/resources/resources.service'
import { getResourceAdapter } from '~/adapters/resources/getResource.adapter'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'

const sessionStore = useSessionStore()
const router = useRouter()
const [loading, callToFetch] = useFetchAndLoad()
const items = ref([])

const headers = [
    { title: '', sortable: false, key: 'id' },
    { title: 'Nombre de recurso', sortable: true, key: 'title' },
    { title: 'Última Actualizacion', sortable: true, key: 'fecha_actualizacion' },
    { title: 'Fecha de publicación', sortable: true, key: 'date_formated' },
    { title: 'Acciones', key: 'actions', sortable: false },
]

onMounted(() => {
    getData()
    sessionStore.setContent('three')
})

const getData = () => {
    const fetch = async () => await callToFetch(getResourcesService())
    const success = (data) => {
        items.value = getResourceAdapter(data)
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido obtener registros de usuarios:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const createNewResource = () => {
    router.push('/management/contents/newcontent/')
    sessionStore.setRoute('/management/contents/newcontent/')
}
</script>

<template>
    <v-row justify="end" v-show="!loading" class="ma-0">
        <InputsBtnPrimary :icon="'gridicons:add-outline'" :event="createNewResource">Crear recurso</InputsBtnPrimary>
    </v-row>
    <DataTable
        :items="items"
        :headers="headers"
        :loading="loading"
        :pageSizes="[10, 25, 50, 100]"
        searchLabel="Busca por título , fecha , data o ID"
    >
        <template #item.id></template>
        <template #item.date_formated="{ item }">
            {{ item.columns?.date_formated || '--' }}
        </template>
        <template #item.fecha_actualizacion="{ item }">
            {{ moment(item.columns?.fecha_actualizacion).format('DD-MM-YYYY, HH:mm') || '--' }}
        </template>
        <template #item.actions="{ item }">
            <ResourceActionsTable :reloadTable="getData" :item="item.columns" />
        </template>
    </DataTable>
</template>
