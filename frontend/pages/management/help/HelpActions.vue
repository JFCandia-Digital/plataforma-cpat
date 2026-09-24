<script setup>
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { deleteFAQService } from '~/services/help/help.service'
import { useSessionStore } from '~/stores/session.store'
import { useAlertsStore } from '~/stores/alerts.store'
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

const deleteRecordDialog = ref(false)
const [loadingDeleteUser, callToFetchDeleteUser] = useFetchAndLoad()

const deleteFaqData = () => {
    const fetch = async () => await callToFetchDeleteUser(deleteFAQService(props.item.id))
    const success = (res) => {
        deleteUserDialog.value = false

        props.reloadTable()
        alertsStore.setAlert({
            type: 'success',
            text: 'Enunciado eliminado correctamente',
        })
    }
    const failed = (err) => {
        alertsStore.setAlert({
            type: 'failed',
            text: 'Error al eliminar el enunciado',
        })
        throw 'No se ha podido eliminar el registro:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const editItem = () => {
    router.push('/management/help/form/' + props.item?.id)
    sessionStore.setRoute('/management/help/form/')
}
</script>

<template>
    <v-row :style="'min-width: 70px'">
        <v-col class="inline-flex items-center justify-end">
            <div class="inline-flex items-center">
                <InputsBtnTerciaryIcon :icon="'mdi:pencil-outline'" :event="editItem" :size="'x-small'" />
                <v-dialog v-model="deleteRecordDialog" width="600">
                    <template v-slot:activator="{ props: activatorProps }">
                        <InputsBtnTerciaryIcon
                            :icon="'mdi:trash-can-outline'"
                            :loading="deleteRecordDialog"
                            :disabled="props.disabled"
                            :event="() => (deleteRecordDialog = true)"
                            :size="'x-small'"
                        />
                    </template>
                    <v-card class="py-2 text-text">
                        <v-card-text :style="'font-size: 18px !important; font-weight: 500;'"> ¿Eliminar pregunta? </v-card-text>
                        <v-divider></v-divider>
                        <v-card-text class="my-8 w-100 text-center">
                            {{ props.item.question }}
                        </v-card-text>
                        <v-card-actions>
                            <v-spacer></v-spacer>
                            <InputsBtnSecondary class="px-4" :event="() => (deleteRecordDialog = false)">
                                Cancelar
                            </InputsBtnSecondary>
                            <InputsBtnPrimary class="px-4" :event="deleteFaqData"> Eliminar</InputsBtnPrimary>
                        </v-card-actions>
                    </v-card>
                </v-dialog>
            </div>
        </v-col>
    </v-row>
</template>
