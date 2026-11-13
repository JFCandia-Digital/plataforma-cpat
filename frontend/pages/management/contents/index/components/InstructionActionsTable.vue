<script setup>
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { deleteInstructionService } from '~/services/contents/deleteInstruction.service'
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

const editItem = () => {
    router.push('/management/contents/editinstruction/' + props.item?.id)
    sessionStore.setRoute('/management/contents/editinstruction/')
}

const deleteUser = () => {
    deleteUserDialog.value = true
}

const [loadingDeleteUser, callToFetchDeleteUser] = useFetchAndLoad()
const deleteResourceData = () => {
    const fetch = async () => await callToFetchDeleteUser(deleteInstructionService(props.item.id))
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
        throw new Error('No se ha podido eliminar el registro:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <v-row :style="'min-width: 70px'">
        <v-col class="inline-flex items-center justify-center">
            <div class="inline-flex items-center">
                <InputsBtnTerciaryIcon :icon="'mdi:pencil-outline'" :size="'x-small'" :event="editItem" />
            </div>
        </v-col>
    </v-row>
</template>
