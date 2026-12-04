<script setup>
import DataTable from '~/components/management/DataTable.vue'
import { showApiErrors } from '~/utils/apiErrorMessages'
import { getTeamService } from '~/services/team/getTeam.service'
import TeamActionsTable from './TeamActionsTable.vue'
import { getTeamAdapter } from '~/adapters/team/getTeam.adapter'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'
import { useAlertsStore } from '~/stores/alerts.store'
import { useRouter } from '#imports'

const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()
const router = useRouter()
const items = ref([])

const headers = [
    { title: 'Rut', align: 'start', sortable: true, key: 'rut' },
    { title: 'Nombre', sortable: true, key: 'nombres' },
    { title: 'Perfil', sortable: true, key: 'perfil_etiqueta' },
    { title: 'Acciones', key: 'actions', sortable: false },
    { title: 'apellidos', key: 'apellidos' },
    { title: 'perfil_id', sortable: true, key: 'perfil_id' },
]

onMounted(() => {
    if ([2, 3, 4, 8].includes(sessionStore.profile?.profile?.profile_id)) getData()
})

const [loadingTeamData, callToFetchTeamData] = useFetchAndLoad()
const getData = () => {
    const fetch = async () => await callToFetchTeamData(getTeamService(sessionStore.profile.oae_id, sessionStore.user.rut))
    const success = (data) => {
        // Admin (1), invitado general (6) y perfil 7 no se listan en el equipo.
        items.value = getTeamAdapter(data.Items).filter((item) => ![1, 6, 7].includes(item.perfil_id))
    }
    const failed = (err) => {
        showApiErrors(alertsStore, err, 'No se han podido obtener registros de equipos de trabajo')
        throw new Error('ERROR: No se han podido obtener registros de equipos de trabajo:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

// No se puede editar ni borrar a sí mismo con el perfil activo.
// const isCurrentUser = (row) => row.rut == sessionStore.user.rut && row.perfil_etiqueta == sessionStore.profile.profile.label
const isCurrentUser = (row) => row.rut == sessionStore.user.rut

const addUserTeam = () => {
    router.push('/team/newuser')
    sessionStore.setRoute('/team/newuser')
}
</script>

<template>
    <DataTable
        :items="items"
        :headers="headers"
        :loading="loadingTeamData"
        :hiddenColumns="['apellidos', 'perfil_id']"
        :pageSizes="[5, 10, 15, 25, 50]"
        :initialItemsPerPage="5"
        searchLabel="Busca por nombre, perfil o rut"
    >
        <template v-if="sessionStore.profile.profile.policies.includes('create_team')" #toolbar>
            <InputsBtnPrimary :icon="'gg:add'" :event="addUserTeam"> Agregar usuario </InputsBtnPrimary>
        </template>
        <template #item.rut="{ item }">
            <div :style="'min-width: 120px'">{{ item.columns.rut || '--' }}</div>
        </template>
        <template #item.nombres="{ item }">
            <div :style="'min-width: 120px'">{{ item.columns.nombres + ' ' + item.columns.apellidos || '--' }}</div>
        </template>
        <template #item.perfil_etiqueta="{ item }">
            <div :style="'min-width: 120px'">{{ item.columns.perfil_etiqueta || '--' }}</div>
        </template>
        <template #item.actions="{ item }">
            <TeamActionsTable :disabled="isCurrentUser(item.columns)" :reloadTable="getData" :item="item.columns" />
        </template>
    </DataTable>
</template>
