<script setup>
import DataTable from '~/components/management/DataTable.vue'
import { getPeriodsOaesDetailAdapter } from '~/adapters/periods/getPeriodsOaesDetail.adapter'
import { getPeriodsOaesDetailService } from '~/services/periods/getPeriodsOaesDetail.service'
import { patchPeriodService } from '~/services/periods/periods.service'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'
import { useAlertsStore } from '~/stores/alerts.store'
import { showApiErrors } from '~/utils/apiErrorMessages'

const props = defineProps({
    processId: { type: Number },
    setPeriodName: { type: Function },
})

const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()

const items = ref([])
const showDialog = ref(false)
const selectedId = ref('')

const headers = [
    { title: 'Id', align: 'start', key: 'oae_id' },
    { title: 'Institución', key: 'oae' },
    { title: 'Ministerio', key: 'ministerio' },
    { title: 'Estado', key: 'state' },
    { title: 'Acciones', key: 'actions', sortable: false },
    { title: 'habilitado', key: 'enabled' },
    { title: 'estado_id', key: 'state_id' },
]

onMounted(() => {
    getData()
})

const [loadingItems, callToFetchItems] = useFetchAndLoad()
const getData = () => {
    const fetch = async () =>
        await callToFetchItems(getPeriodsOaesDetailService(sessionStore.profile.oae_id, sessionStore.user.rut, props.processId))
    const success = (res) => {
        const data = getPeriodsOaesDetailAdapter(res.Items)
        items.value = data
        data.length && props.setPeriodName(data[0].period_name)
    }
    const failed = (err) => {
        throw new Error('ERROR: No se ha podido obtener el detalle del proceso:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const [, callToFetchTogglePeriod] = useFetchAndLoad()
const togglePeriod = (oae_id) => {
    const fetch = async () => await callToFetchTogglePeriod(patchPeriodService(props.processId, oae_id))
    const success = () => {
        getData()
        alertsStore.setAlert({
            type: 'success',
            text: 'La institución fue actualizada exitosamente',
        })
        selectedId.value = ''
        showDialog.value = false
    }
    const failed = (err) => {
        selectedId.value = ''
        showDialog.value = false
        showApiErrors(alertsStore, err, 'Ha habido un error al actualizar la institución ' + oae_id)
        throw new Error('ERROR: No se ha podido cambiar el status del periodo:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const askClose = (oae_id) => {
    selectedId.value = oae_id
    showDialog.value = true
}
</script>

<template>
    <DataTable
        :items="items"
        :headers="headers"
        :loading="loadingItems"
        :hiddenColumns="['enabled', 'state_id']"
        searchLabel="Ingresa nombre de la institución y/o ministerio"
    >
        <template #item.oae="{ item }">
            {{ item.columns.oae || '--' }}
        </template>
        <template #item.ministerio="{ item }">
            {{ item.columns.ministerio || '--' }}
        </template>
        <template #item.state="{ item }">
            <div class="w-100 inline-flex" :style="'min-width: 160px'">
                <TextsChipSection v-show="item.columns.state && item.columns.state != ''">
                    {{ item.columns.state }}
                </TextsChipSection>
            </div>
        </template>
        <template #item.actions="{ item }">
            <div class="w-100 inline-flex justify-center">
                <InputsBtnPrimary :event="() => askClose(item.columns.oae_id)" v-if="[1, 3, 6].includes(item.columns.state_id)">
                    Cerrar proceso
                </InputsBtnPrimary>
                <InputsBtnSecondary :event="() => togglePeriod(item.columns.oae_id)" :size="'small'" v-else>
                    Abrir proceso
                </InputsBtnSecondary>
            </div>
        </template>
    </DataTable>

    <v-dialog v-model="showDialog" width="560">
        <v-card class="py-2 text-text">
            <v-card-text :style="'font-size: 18px !important; font-weight: 500;'"> Cerrar proceso </v-card-text>
            <v-divider></v-divider>
            <v-card-text class="my-8 w-100 text-center py-1" style="font-size: 16px">
                ¿Estás seguro de que deseas cerrar el proceso para esta institución?
            </v-card-text>
            <v-card-actions>
                <v-spacer></v-spacer>
                <InputsBtnSecondary style="border: none; box-shadow: initial" class="px-4" :event="() => (showDialog = false)">
                    Cancelar
                </InputsBtnSecondary>
                <InputsBtnPrimary class="px-4" :event="() => togglePeriod(selectedId)"> Cerrar proceso </InputsBtnPrimary>
            </v-card-actions>
        </v-card>
    </v-dialog>
</template>
