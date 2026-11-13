<script setup>
import DataTable from '~/components/management/DataTable.vue'
import { safeRichText } from '~/helpers/richText'
import moment from '~/utils/customMoment'
import { getNotificationsService } from '~/services/notifications/getNotifications.service'
import NotificationsActionsTable from './NotificationsActionsTable.vue'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'

const [loading, callToFetch] = useFetchAndLoad()
const items = ref([])

const headers = [
    { title: 'ID', align: 'start', sortable: true, key: 'from_id' },
    { title: 'Titulo', sortable: true, key: 'subject' },
    { title: 'Fecha de envío', sortable: true, key: 'send_date' },
    { title: 'Acciones', key: 'actions', sortable: false },
    { title: 'id_back', key: 'id', sortable: false },
]

onMounted(() => {
    getData()
})

const getData = () => {
    const fetch = async () => await callToFetch(getNotificationsService())
    const success = (data) => {
        items.value = data.items
    }
    const failed = (err) => {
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
        :hiddenColumns="['id']"
        searchLabel="Busca por título , fecha , data o ID"
    >
        <template #item.subject="{ item }">
            <div v-html="safeRichText(item.columns.subject)"></div>
        </template>
        <template #item.send_date="{ item }">
            {{ moment(new Date(item.columns.send_date), 'DD-MM-YYYY').format('DD-MM-YYYY') || '--' }}
        </template>
        <template #item.actions="{ item }">
            <NotificationsActionsTable :item="item.columns" />
        </template>
    </DataTable>
</template>

<style lang="scss">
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
