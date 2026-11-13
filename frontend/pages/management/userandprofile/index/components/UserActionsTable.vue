<script setup>
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { deleteUsersService } from '~/services/users/deleteUsers.service'
import { useSessionStore } from '~/stores/session.store'
import { useAlertsStore } from '~/stores/alerts.store'
const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()
const router = useRouter()
const deleteUserDialog = ref(false)

const props = defineProps({
    item: { type: Object },
    reloadTable: { type: Function },
})

const editItem = () => {
    router.push('/management/userandprofile/edituser/' + props.item?.rut)
    sessionStore.setRoute('/management/userandprofile/edituser/')
}

const deleteUser = () => {
    deleteUserDialog.value = true
}

const deleteAllUserData = () => {
    for (let profile of props.item.profiles) {
        deleteUserData({
            oae_id: profile.oae_id,
            perfil_id: profile.profile_id,
        })
    }
}

const [loadingDeleteUser, callToFetchDeleteUser] = useFetchAndLoad()
const deleteUserData = (data) => {
    const fetch = async () =>
        await callToFetchDeleteUser(deleteUsersService(sessionStore.profile.oae_id, sessionStore.user.rut, props.item.rut, data))
    const success = (res) => {
        deleteUserDialog.value = false
        props.reloadTable()
        alertsStore.setAlert({
            type: 'success',
            text: 'El usuario se ha eliminado exitosamente',
        })
    }
    const failed = (err) => {
        alertsStore.setAlert({
            type: 'failed',
            text: 'Ha habido un error al eliminar al usuario',
        })
        throw new Error('No se ha podido eliminar el registro:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <v-row :style="'min-width: 70px; width: 70px'">
        <v-col class="inline-flex items-center justify-center">
            <div class="inline-flex items-center">
                <InputsBtnTerciaryIcon :icon="'mdi:pencil-outline'" :event="editItem" :size="'x-small'" />
                <v-dialog v-model="deleteUserDialog" width="560">
                    <template v-slot:activator="{ props }">
                        <InputsBtnTerciaryIcon
                            :icon="'mdi:trash-can-outline'"
                            :loading="loadingDeleteUser"
                            :disabled="loadingDeleteUser"
                            :event="deleteUser"
                            :size="'x-small'"
                        />
                    </template>
                    <v-card class="py-2 text-text">
                        <v-card-text :style="'font-size: 18px !important; font-weight: 500;'"> Eliminar usuario </v-card-text>
                        <v-divider></v-divider>
                        <v-card-text class="mt-8 w-100 text-center py-1" style="font-size: 16px">
                            ¿Estas seguro que deseas eliminar al usuario<br />
                            <p style="font-weight: 500">{{ props.item?.full_name }}?</p>
                        </v-card-text>
                        <v-card-text :style="'font-size: 14px'" class="w-100 text-center py-1">
                            {{ props.item?.profile }}
                        </v-card-text>
                        <v-card-text :style="'font-size: 14px'" class="mb-8 w-100 text-center py-1">
                            {{ props.item?.oae }}
                        </v-card-text>
                        <v-card-actions>
                            <v-spacer></v-spacer>
                            <InputsBtnSecondary
                                style="border: none; box-shadow: initial"
                                class="px-4"
                                :event="() => (deleteUserDialog = false)"
                            >
                                Cancelar
                            </InputsBtnSecondary>
                            <InputsBtnPrimary class="px-4" :event="deleteAllUserData"> Eliminar usuario</InputsBtnPrimary>
                        </v-card-actions>
                    </v-card>
                </v-dialog>
            </div>
        </v-col>
    </v-row>
</template>
