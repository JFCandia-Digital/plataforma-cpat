<script setup>
import DataTable from '~/components/management/DataTable.vue'
import { getPeriodsAdapter } from '~/adapters/periods/getPeriods.adapter'
import { getPeriodsService } from '~/services/periods/getPeriods.service'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'

const props = defineProps({
    // Componente de acciones de cada fila; recibe :item y :reloadTable
    actionsComponent: { type: Object, required: true },
    // Nombre en plural para el mensaje de error ("periodos", "procesos")
    entityLabel: { type: String, default: 'periodos' },
    startDateTitle: { type: String, default: 'Fecha inicial' },
})

const sessionStore = useSessionStore()
const items = ref([])

const headers = [
    { title: 'id', align: 'start', key: 'id' },
    { title: 'Periodo', key: 'periodo' },
    { title: props.startDateTitle, key: 'fecha_inicial' },
    { title: 'Fecha fin', key: 'fecha_final' },
    { title: 'Acciones', key: 'actions', sortable: false },
]

onMounted(() => {
    getData()
})

const [loadingItems, callToFetchItems] = useFetchAndLoad()
const getData = () => {
    const fetch = async () => await callToFetchItems(getPeriodsService(sessionStore.profile.oae_id, sessionStore.user.rut))
    const success = (res) => {
        items.value = getPeriodsAdapter(res.Items)
    }
    const failed = (err) => {
        throw `ERROR: No se han podido obtener ${props.entityLabel}:: ` + err
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <DataTable :items="items" :headers="headers" :loading="loadingItems" searchLabel="Ingresa nombre del periodo">
        <template #item.periodo="{ item }">
            {{ item.columns.periodo || '--' }}
        </template>
        <template #item.fecha_inicial="{ item }">
            {{ customMoment.utc(item.columns.fecha_inicial).format('DD-MM-YYYY HH:mm') || '--' }}
        </template>
        <template #item.fecha_final="{ item }">
            {{ customMoment.utc(item.columns.fecha_final).format('DD-MM-YYYY HH:mm') || '--' }}
        </template>
        <template #item.actions="{ item }">
            <component :is="actionsComponent" :reloadTable="getData" :item="item.columns" />
        </template>
        <template #empty>
            <v-col sm="12" class="border py-8" :style="'border-radius: 6px; min-height: 260px'">
                <div class="d-flex justify-center">
                    <img src="/img/open_folder.svg" alt="Imagen de bienvenida" />
                </div>
                <div class="d-flex justify-center">
                    <v-card-text class="font-bold text-center">Por ahora no tienes periodos creadas</v-card-text>
                </div>
            </v-col>
        </template>
    </DataTable>
</template>
