<script setup>
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useAlertsStore } from '~/stores/alerts.store'
import { deleteResourceService } from '~/services/contents/deleteResource.service'
import { useSessionStore } from '~/stores/session.store'
import { useRecordStore } from '~/stores/record.store'
const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()
const recordStore = useRecordStore()
const router = useRouter()
const deleteUserDialog = ref(false)

const props = defineProps({
    item: { type: Object },
    reloadTable: { type: Function },
})

const editItem = () => {
    router.push('/management/contents/editcontent/' + props.item?.id)
    sessionStore.setRoute('/management/contents/editcontent/')
}

const deleteUser = () => {
    deleteUserDialog.value = true
}

const [loadingDeleteUser, callToFetchDeleteUser] = useFetchAndLoad()
const deleteResourceData = () => {
    const fetch = async () => await callToFetchDeleteUser(deleteResourceService(props.item.id))
    const success = (res) => {
        deleteUserDialog.value = false
        alertsStore.setAlert({
            type: 'success',
            text: 'Recurso eliminado exitosamente',
        })
        props.reloadTable()
    }
    const failed = (err) => {
        alertsStore.setAlert({
            type: 'failed',
            text: 'Error al eliminar el recurso',
        })
        throw new Error('No se ha podido eliminar el registro:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <v-row :style="'min-width: 70px'">
        <v-col class="inline-flex items-center justify-center">
            <div class="inline-flex items-center">
                <InputsBtnTerciaryIcon :icon="'mdi:pencil-outline'" :event="editItem" :size="'x-small'" />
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
                            ¿Está seguro de querer eliminar el recurso?
                        </v-card-text>
                        <v-divider></v-divider>
                        <v-card-text class="mt-8 w-100 text-center py-1">
                            <u>{{ props.item?.doc_title }}</u>
                        </v-card-text>

                        <v-card-actions>
                            <v-spacer></v-spacer>
                            <InputsBtnSecondary class="px-4" :event="() => (deleteUserDialog = false)">
                                Cancelar
                            </InputsBtnSecondary>
                            <InputsBtnPrimary class="px-4" :event="deleteResourceData"> Eliminar</InputsBtnPrimary>
                        </v-card-actions>
                    </v-card>
                </v-dialog>
            </div>
        </v-col>
    </v-row>
</template>
