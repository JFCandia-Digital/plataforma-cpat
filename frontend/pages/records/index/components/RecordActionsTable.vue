<script setup>
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { getPeriodsStatusService } from '~/services/periods/getPeriodsStatus.service'
import { getPeriodStateAdapter } from '~/adapters/periods/getPeriodState.adapter'
import { deleteRecordService } from '~/services/records/deleteRecord.service'
import { useSessionStore } from '~/stores/session.store'
import { useRecordStore } from '~/stores/record.store'
import { useAlertsStore } from '~/stores/alerts.store'
import { setStatusRecords } from '~/services/records/setStatusRecord.service'
import { usePolicie } from '~/composables/usePolicie'

const sessionStore = useSessionStore()
const recordStore = useRecordStore()
const alertsStore = useAlertsStore()
const router = useRouter()
const deleteRecordDialog = ref(false)

const props = defineProps({
    item: { type: Object },
    reloadTable: { type: Function },
    status: { type: String },
    habilitado: { type: Boolean },
})

const profileID = sessionStore.profile?.profile.profile_id
// const profile_state = sessionStore.period?.estado
const profile_state = props.habilitado

const editItem = () => {
    recordStore.setInfo({
        id: props.item?.id,
        code: props.item?.code,
        type_record: props?.item?.type_record,
        type_record_label: props?.item?.type_record_label,
        update_at: props.item?.update_at,
        created_at: props.item?.created_at,
        new_record: false,
        state: props.item?.estado,
        edit_type_record: null,
        loading: true,
    })
    sessionStore.setRoute('/records/form/')
    router.push('/records/form/' + props.item?.id)
}

const deleteItem = () => {
    deleteRecordDialog.value = true
}

const resetItem = () => {
    const fetch = async () =>
        await callToFetchDeleteRecord(setStatusRecords(props.item?.id, sessionStore.profile.oae_id, sessionStore.user.rut))
    const success = (res) => {
        props.reloadTable()
        alertsStore.setAlert({
            type: 'success',
            text: 'El registro se ha restaurado exitosamente',
        })
    }
    const failed = (err) => {
        alertsStore.setAlert({
            type: 'failed',
            text: 'No se ha podido restaurar el registro',
        })
        throw 'No se ha podido restaurar el registro:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const [loadingDeleteRecrod, callToFetchDeleteRecord] = useFetchAndLoad()
const deleteRecord = () => {
    const fetch = async () =>
        await callToFetchDeleteRecord(deleteRecordService(sessionStore.profile.oae_id, props.item?.id, sessionStore.user.rut))
    const success = (res) => {
        deleteRecordDialog.value = false
        props.reloadTable()
        alertsStore.setAlert({
            type: 'success',
            text: 'El registro se ha eliminado exitosamente',
        })
    }
    const failed = (err) => {
        alertsStore.setAlert({
            type: 'failed',
            text: 'No se ha podido eliminar el registro',
        })
        throw 'No se ha podido eliminar el registro:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const iCanSee = computed(() => {
    switch (profileID) {
        case 1: //ADM
            switch (props.status) {
                case 'Borrado':
                    return {
                        show: true,
                        edit: false,
                        delete: true,
                        reset: true,
                    }
                case 'Pendiente':
                    return {
                        show: false,
                        edit: true,
                        delete: true,
                        reset: false,
                    }

                case 'Completado':
                    return {
                        show: false,
                        edit: true,
                        delete: true,
                        reset: false,
                    }
                default:
                    return {
                        show: true,
                        edit: false,
                        delete: true,
                        reset: false,
                    }
            }
        case 2: //CTD
            switch (props.status) {
                case 'Borrado':
                    return {
                        show: true,
                        edit: false,
                        delete: false,
                        reset: props.habilitado,
                    }
                case 'Pendiente':
                    return {
                        show: props.habilitado,
                        edit: props.habilitado,
                        delete: props.habilitado,
                        reset: false,
                    }

                case 'Completado':
                    return {
                        show: props.habilitado,
                        edit: props.habilitado,
                        delete: props.habilitado,
                        reset: false,
                    }
                default:
                    return {
                        show: true,
                        edit: false,
                        delete: true,
                        reset: false,
                    }
            }
        case 3: //AI
            switch (props.status) {
                case 'Borrado':
                    return {
                        show: true,
                        edit: false,
                        delete: false,
                        reset: profile_state,
                    }
                case 'Pendiente':
                    return {
                        show: profile_state,
                        edit: profile_state,
                        delete: profile_state,
                    }

                case 'Completado':
                    return {
                        show: profile_state,
                        edit: profile_state,
                        delete: profile_state,
                        reset: false,
                    }
                default:
                    return {
                        show: true,
                        edit: false,
                        delete: true,
                        reset: false,
                    }
            }
        case 4: //EDT
            switch (props.status) {
                case 'Borrado':
                    return {
                        show: true,
                        edit: false,
                        delete: false,
                        reset: profile_state,
                    }
                case 'Pendiente':
                    return {
                        show: profile_state,
                        edit: profile_state,
                        delete: profile_state,
                    }

                case 'Completado':
                    return {
                        show: profile_state,
                        edit: profile_state,
                        delete: profile_state,
                    }
                default:
                    return {
                        show: true,
                        edit: false,
                        delete: true,
                        reset: false,
                    }
            }
        default:
            return {
                show: true,
                edit: false,
                delete: false,
                reset: false,
            }
    }
})
</script>

<template>
    <v-row :style="'min-width: 70px'">
        <v-col>
            <div class="inline-flex items-center">
                <v-tooltip :text="iCanSee.edit && usePolicie('edit_records') ? 'Editar' : 'Ver'">
                    <template v-slot:activator="{ props }">
                        <InputsBtnTerciaryIcon
                            v-bind="props"
                            :icon="
                                iCanSee.edit && usePolicie('edit_records') ? 'mdi:pencil-outline' : 'mdi:text-box-search-outline'
                            "
                            :event="editItem"
                            :size="'x-small'"
                            aria-label="Editar"
                        />
                    </template>
                </v-tooltip>

                <v-tooltip text="Restaurar">
                    <template v-slot:activator="{ props }">
                        <InputsBtnTerciaryIcon
                            v-if="iCanSee.reset"
                            v-bind="props"
                            :icon="'mdi:restart'"
                            :event="resetItem"
                            :size="'x-small'"
                        />
                    </template>
                </v-tooltip>

                <v-tooltip text="Eliminar">
                    <template v-slot:activator="{ props }">
                        <InputsBtnTerciaryIcon
                            v-if="iCanSee.delete && usePolicie('delete_records')"
                            v-bind="props"
                            :icon="'mdi:trash-can-outline'"
                            :loading="deleteRecordDialog"
                            :disabled="deleteRecordDialog"
                            :event="deleteItem"
                            :size="'x-small'"
                        />
                    </template>
                </v-tooltip>

                <v-dialog v-if="iCanSee.delete && usePolicie('delete_records')" v-model="deleteRecordDialog" width="600">
                    <v-card class="py-2 text-text">
                        <v-card-text :style="'font-size: 18px !important; font-weight: 500;'">
                            ¿Está seguro de querer eliminar el registro?
                        </v-card-text>
                        <v-divider></v-divider>
                        <v-card-text class="my-8 w-100 text-center"> {{ props.item.name }}</v-card-text>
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
