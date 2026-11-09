<script setup>
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { deleteTeamService } from '~/services/team/deleteTeam.service'
import { useSessionStore } from '~/stores/session.store'
import { useAlertsStore } from '~/stores/alerts.store'
import { useRouter } from '#imports'
import { getTeamService } from '~/services/team/getTeam.service'
import { getTeamAdapter } from '~/adapters/team/getTeam.adapter'

const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()
const router = useRouter()

const props = defineProps({
    item: { type: Object },
    reloadTable: { type: Function },
    disabled: { type: Boolean, default: true },
})

const deleteRecordDialog = ref(false)

onMounted(() => {
    getTeamCount()
})

const [loadingGetUsers, callToFetchGetUsers] = useFetchAndLoad()
const [loadingGetTeam, callToFetchTeamData] = useFetchAndLoad()

const getTeamCount = () => {
    const fetch = async () => await callToFetchTeamData(getTeamService(sessionStore.profile.oae_id, sessionStore.user.rut))
    const success = (data) => {
        const formatData = getTeamAdapter(data.Items)
        const count = formatData.filter((obj) => obj.perfil_id === 3 || obj.perfil_id === 4 || obj.perfil_id === 8).length
        sessionStore.setPeriodActive({ ...sessionStore.period, teamCount: count })

        sessionStore.setTeamOae({ ...sessionStore.team, teamOae: formatData })
    }
    const failed = (err) => {
        if (err?.response && err.response?.data) {
            Object.keys(err.response.data).map((obj) => {
                alertsStore.setAlert({
                    type: 'failed',
                    text: err.response.data[obj],
                })
            })
        } else {
            alertsStore.setAlert({
                type: 'failed',
                text: 'No se han podido obtener registros de equipos de trabajo',
            })
        }
        throw 'ERROR: No se han podido obtener registros de equipos de trabajo:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const deleteRecord = () => {
    const fetch = async () =>
        await callToFetchGetUsers(
            deleteTeamService(sessionStore.profile.oae_id, sessionStore.user.rut, props.item.rut, props.item.perfil_id)
        )
    const success = (res) => {
        //sessionStore.profile.profile.is_first_login
        getTeamCount()
        alertsStore.setAlert({
            type: 'success',
            text: 'El usuario fue eliminado exitosamente',
        })
        deleteRecordDialog.value = false
        props.reloadTable()
    }
    const failed = (err) => {
        if (err?.response && err.response?.data) {
            Object.keys(err.response.data).map((obj) => {
                alertsStore.setAlert({
                    type: 'failed',
                    text: err.response.data[obj],
                })
            })
        } else {
            alertsStore.setAlert({
                type: 'failed',
                text: 'No se han podido eliminar al usuarios',
            })
        }
        throw 'ERROR: No se han podido eliminar al usuarios:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const editUser = () => {
    router.push('/team/edituser/' + props.item?.rut)
    sessionStore.setRoute('/team/edituser/')
}
</script>

<template>
    <v-row :style="'min-width: 70px;'">
        <v-col class="inline-flex items-center justify-center">
            <div class="inline-flex items-center">
                <InputsBtnTerciaryIcon
                    v-if="
                        sessionStore.profile.profile.policies.includes('edit_team') ||
                        sessionStore.profile.profile.policies.includes('view_team')
                    "
                    :icon="
                        sessionStore.profile.profile.policies.includes('edit_team')
                            ? 'mdi:pencil-outline'
                            : 'mdi:text-box-search-outline'
                    "
                    :disabled="props.disabled"
                    :event="editUser"
                    :size="'x-small'"
                />
                <v-dialog v-model="deleteRecordDialog" width="600">
                    <template v-slot:activator="{ props: activatorProps }">
                        <InputsBtnTerciaryIcon
                            v-if="sessionStore.profile.profile.policies.includes('delete_team')"
                            :icon="'mdi:trash-can-outline'"
                            :loading="deleteRecordDialog"
                            :disabled="props.disabled"
                            :event="() => (deleteRecordDialog = true)"
                            :size="'x-small'"
                        />
                    </template>
                    <v-card class="py-2 text-text">
                        <v-card-text :style="'font-size: 18px !important; font-weight: 500;'">
                            ¿Eliminar el usuario del equipo de trabajo?
                        </v-card-text>
                        <v-divider></v-divider>
                        <v-card-text class="my-8 w-100 text-center">
                            {{ props.item.nombres + ' ' + props.item.apellidos }}
                        </v-card-text>
                        <v-card-actions>
                            <v-spacer></v-spacer>
                            <InputsBtnSecondary class="px-4" :event="() => (deleteRecordDialog = false)">
                                Cancelar
                            </InputsBtnSecondary>
                            <InputsBtnPrimary class="px-4" :event="deleteRecord"> Eliminar</InputsBtnPrimary>
                        </v-card-actions>
                    </v-card>
                </v-dialog>
            </div>
        </v-col>
    </v-row>
</template>
