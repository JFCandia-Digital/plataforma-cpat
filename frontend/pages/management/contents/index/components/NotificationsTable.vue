<script setup>
import DataTable from '~/components/management/DataTable.vue'
import NotificationActionsTable from './NotificationActionsTable.vue'
import { getNotificationsService } from '~/services/contents/getNotifications.service'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'

const sessionStore = useSessionStore()
const [loading, callToFetch] = useFetchAndLoad()
const items = ref([])

const headers = [
    { title: 'ID', sortable: true, key: 'id' },
    { title: 'Asunto de la notificación', sortable: true, key: 'subject' },
    { title: 'Destinatario', sortable: true, key: 'profile_destination' },
    { title: 'Estado', sortable: true, key: 'is_active' },
    { title: 'Acciones', key: 'actions', sortable: false },
]

const getColorState = (state) => {
    if (state == null) return 'c_primary'
    if (state == true) return 'c_success'
    if (state == false) return 'c_warning'
}

onMounted(() => {
    getData()
    sessionStore.setContent('two')
})

const getData = () => {
    const fetch = async () => await callToFetch(getNotificationsService())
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
        :pageSizes="[10, 25, 50, 100]"
        :initialSortBy="[{ key: 'last_update', order: 'desc' }]"
        searchLabel="Busca por título , fecha , data o ID"
    >
        <template #item.id="{ item }">
            <div style="width: 40px">
                {{ item.columns?.id || '--' }}
            </div>
        </template>
        <template #item.subject="{ item }">
            {{ item.columns?.subject || item.columns?.titulo || '--' }}
        </template>
        <template #item.is_active="{ item }">
            <v-chip
                :style="'font-size: ' + (sessionStore.size + 16) + 'px'"
                :class="'border-transparent bg-' + getColorState(item.columns.is_active)"
            >
                {{ item.columns?.is_active ? 'Activado' : 'Desactivado' }}
            </v-chip>
        </template>
        <template #item.actions="{ item }">
            <NotificationActionsTable :reloadTable="getData" :item="item.columns" />
        </template>
    </DataTable>
</template>
