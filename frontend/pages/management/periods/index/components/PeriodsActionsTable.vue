<script setup>
import { usePolicie } from '~/composables/usePolicie'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { deletePeriodsService } from '~/services/periods/deletePeriods.service'
import { useSessionStore } from '~/stores/session.store'
import { useRecordStore } from '~/stores/record.store'
import { useAlertsStore } from '~/stores/alerts.store'
const sessionStore = useSessionStore()
const recordStore = useRecordStore()
const alertsStore = useAlertsStore()

const router = useRouter()
const deleteRecordDialog = ref(false)

const props = defineProps({
    item: { type: Object },
    reloadTable: { type: Function },
})

const editItem = () => {
    router.push('/management/periods/edit/' + props.item?.id)
    sessionStore.setRoute('/management/periods/edit/')
}

const deleteItem = () => {
    deleteRecordDialog.value = true
}

const [loadingDeleteRecrod, callToFetchDeleteRecord] = useFetchAndLoad()
const deleteRecord = () => {
    const fetch = async () =>
        await callToFetchDeleteRecord(
            deletePeriodsService(
                sessionStore.profile.oae_id,
                sessionStore.user.rut,
                props.item?.id,
                sessionStore.profile?.profile?.profile_id
            )
        )
    const success = (res) => {
        deleteRecordDialog.value = false
        props.reloadTable()
        alertsStore.setAlert({
            type: 'success',
            text: 'El periodo ha sido eliminado exitosamente',
        })
    }
    const failed = (err) => {
        if (err?.response && err.response?.data) {
            Object.keys(err.response.data).map((obj) => {
                alertsStore.setAlert({
                    type: 'failed',
                    text: '[' + obj + '] ' + err.response.data[obj],
                })
            })
        } else {
            alertsStore.setAlert({
                type: 'failed',
                text: 'Ha habido un error al eliminar el periodo',
            })
        }
        throw 'No se ha podido eliminar el periodo:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <v-row :style="'min-width: 50px;'">
        <v-col>
            <div class="inline-flex items-center justify-center w-100">
                <InputsBtnTerciaryIcon
                    v-if="usePolicie('edit_periods')"
                    :icon="'mdi:pencil-outline'"
                    :event="editItem"
                    :size="'x-small'"
                />
                <v-dialog v-if="usePolicie('delete_periods')" v-model="deleteRecordDialog" width="600">
                    <template v-slot:activator="{ props }">
                        <InputsBtnTerciaryIcon
                            :icon="'mdi:trash-can-outline'"
                            :loading="deleteRecordDialog"
                            :disabled="deleteRecordDialog"
                            :event="deleteItem"
                            :size="'x-small'"
                        />
                    </template>
                    <v-card class="py-2 text-text">
                        <v-card-text :style="'font-size: 18px !important; font-weight: 500;'">
                            ¿Está seguro de querer eliminar el periodo de actualización?
                        </v-card-text>
                        <v-divider></v-divider>
                        <v-card-text class="my-8 w-100 text-center"> {{ props.item.periodo }}</v-card-text>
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
