<script setup>
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'
import { useAlertsStore } from '~/stores/alerts.store'
import { deleteScheduledTasksService } from '~/services/scheduledtasks/deleteScheduledTasks.service'
const sessionStore = useSessionStore()
const router = useRouter()
const alertsStore = useAlertsStore()
const deleteScheduledDialog = ref(false)

const props = defineProps({
    item: { type: Object },
    reloadTable: { type: Function },
})

const deleteScheduled = () => {
    deleteScheduledDialog.value = true
}
const [loadingDeleteScheduledTasks, callToFetchDeleteUser] = useFetchAndLoad()
const deleteScheduledTasks = () => {
    const fetch = async () => await callToFetchDeleteUser(deleteScheduledTasksService(props.item.id))
    const success = (res) => {
        deleteScheduledDialog.value = false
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
                <!--<InputsBtnTerciaryIcon :icon="'mdi:pencil-outline'" :event="editItem" :size="'x-small'" />-->
                <v-dialog v-model="deleteScheduledDialog" width="600">
                    <template v-slot:activator="{ props }">
                        <InputsBtnTerciaryIcon
                            :icon="'mdi:trash-can-outline'"
                            :loading="loadingDeleteScheduledTasks"
                            :disabled="loadingDeleteScheduledTasks"
                            :event="deleteScheduled"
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
                            <InputsBtnSecondary class="px-4" :event="() => (deleteScheduledDialog = false)">
                                Cancelar
                            </InputsBtnSecondary>
                            <InputsBtnPrimary class="px-4" :event="deleteScheduledTasks"> Eliminar</InputsBtnPrimary>
                        </v-card-actions>
                    </v-card>
                </v-dialog>
            </div>
        </v-col>
    </v-row>
    <!--
    <v-row :style="'min-width: 70px;'">
        <v-col class="inline-flex items-center justify-center">
            <div class="inline-flex items-center">
                <InputsBtnTerciaryIcon :icon="'mdi:pencil-outline'" :event="editItem" :size="'x-small'" />
            </div>
        </v-col>
    </v-row>-->
</template>
