<script setup>
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { deleteUsersService } from '~/services/users/deleteUsers.service'
import { useSessionStore } from '~/stores/session.store'
import { useAlertsStore } from '~/stores/alerts.store'
const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()
const route = useRoute()
const deleteUserDialog = ref(false)

const user_id = ref(route.params?.user_id)

const props = defineProps({
    item: { type: Object },
    reloadTable: { type: Function },
    clearNewProfile: { type: Function, default: () => {} },
})

const deleteUser = () => {
    if (props.item?.temp) {
        props.clearNewProfile()
    } else {
        deleteUserDialog.value = true
    }
}

const [loadingDeleteUser, callToFetchDeleteUser] = useFetchAndLoad()
const deleteUserData = () => {
    const fetch = async () =>
        await callToFetchDeleteUser(
            deleteUsersService(sessionStore.profile.oae_id, sessionStore.user.rut, user_id.value, props.item)
        )

    const success = (res) => {
        deleteUserDialog.value = false
        props.reloadTable()
        alertsStore.setAlert({
            type: 'success',
            text: 'Perfil eliminado exitosamente',
        })
    }
    const failed = (err) => {
        alertsStore.setAlert({
            type: 'failed',
            text: 'Ha ocurrido un error al eliminar el perfil',
        })
        throw new Error('No se ha podido eliminar el registro:: ' + err)
    }

    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <v-row :style="'min-width:90px; width: 90px'">
        <v-col class="inline-flex items-center justify-center">
            <div class="inline-flex items-center">
                <v-dialog v-model="deleteUserDialog" width="600">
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
                        <v-card-text :style="'font-size: 18px !important; font-weight: 500;'">
                            ¿Está seguro de querer eliminar el perfil?
                        </v-card-text>
                        <v-divider></v-divider>
                        <v-card-text class="mt-8 w-100 text-center py-1">
                            <u>{{ props.item?.full_name }}</u>
                        </v-card-text>
                        <v-card-text :style="'font-size: 14px'" class="w-100 text-center py-1">
                            {{ props.item?.perfil }}
                        </v-card-text>
                        <v-card-text :style="'font-size: 14px'" class="mb-8 w-100 text-center py-1">
                            {{ props.item?.oae }}
                        </v-card-text>
                        <v-card-actions>
                            <v-spacer></v-spacer>
                            <InputsBtnSecondary class="px-4" :event="() => (deleteUserDialog = false)">
                                Cancelar
                            </InputsBtnSecondary>
                            <InputsBtnPrimary class="px-4" :event="deleteUserData"> Eliminar</InputsBtnPrimary>
                        </v-card-actions>
                    </v-card>
                </v-dialog>
            </div>
        </v-col>
    </v-row>
</template>
