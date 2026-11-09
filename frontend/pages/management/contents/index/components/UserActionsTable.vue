<script setup>
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { deleteUsersService } from '~/services/users/deleteUsers.service'
import { useSessionStore } from '~/stores/session.store'
import { useRecordStore } from '~/stores/record.store'
const sessionStore = useSessionStore()
const recordStore = useRecordStore()
const router = useRouter()
const deleteUserDialog = ref(false)

const props = defineProps({
    item: { type: Object },
    reloadTable: { type: Function },
})

const editItem = () => {
    router.push('/management/contents/editcontent/' + props.item?.rut)
    sessionStore.setRoute('/management/contents/editcontent/')
}

const deleteUser = () => {
    deleteUserDialog.value = true
}

const [loadingDeleteUser, callToFetchDeleteUser] = useFetchAndLoad()
const deleteUserData = () => {
    const fetch = async () =>
        await callToFetchDeleteUser(
            deleteUsersService(sessionStore.profile.oae_id, sessionStore.user.rut, props.item.rut, {
                ...props.item,
                perfil_id: props.item.profile_id,
            })
        )
    const success = (res) => {
        deleteUserDialog.value = false
        props.reloadTable()
    }
    const failed = (err) => {
        throw 'No se ha podido eliminar el registro:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <v-row :style="'min-width: 70px'">
        <v-col class="inline-flex items-center justify-center">
            <div class="inline-flex items-center">
                <InputsBtnTerciaryIcon :icon="'pencil-outline'" :event="editItem" :size="'x-small'" />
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
                            {{ props.item?.profile }}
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
