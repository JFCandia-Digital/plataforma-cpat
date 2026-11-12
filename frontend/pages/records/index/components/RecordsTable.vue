<script setup>
import AdvancedFiltersToggle from '~/components/management/AdvancedFiltersToggle.vue'
import DataTable from '~/components/management/DataTable.vue'
import RecordActionsTable from './RecordActionsTable.vue'
import { getRecordsService } from '~/services/records/getRecords.service'
import { getRecordsAdapter } from '~/adapters/records/getRecords.adapter'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { usePeriodStatus } from '~/composables/usePeriodStatus'
import { useSessionStore } from '~/stores/session.store'
import { getSelectOptions } from '~~/utils/table.utility'
import { useRecordStore } from '~/stores/record.store'
import { useRouter } from '#imports'

const props = defineProps({
    filterOae: { type: Number },
})

const recordStore = useRecordStore()
const router = useRouter()
const sessionStore = useSessionStore()
const { loadPeriodStatus } = usePeriodStatus()

const showAdvancedFilters = ref(false)
const items = ref([])
const selectFilters = ref([])

const headers = [
    { title: 'Código', sortable: false, key: 'code' },
    { title: 'Nombre del registro', key: 'name' },
    { title: 'Nivel digitalización', key: 'level' },
    { title: 'Tipo de registro', key: 'type_record_label' },
    { title: 'Estado', key: 'state' },
    { title: 'Acciones', key: 'actions', sortable: false },
    { title: '', key: 'id' },
]

// Valor guardado en el registro → etiqueta que se muestra (y al revés para filtrar).
const labeltype = {
    'PA no Trámite': 'Procedimiento FC',
    'PA Trámite': 'Procedimiento FE',
    Trámite: 'Otras tramitaciones',
}
const labeltypereverse = Object.fromEntries(Object.entries(labeltype).map(([value, label]) => [label, value]))

// Estados del período en que se puede crear un registro (el administrador siempre puede).
const OPEN_PERIOD_STATES = ['En proceso', 'Habilitado por la DGD', 'Rechazado por la autoridad']
const canCreateRecord = computed(
    () => OPEN_PERIOD_STATES.includes(sessionStore.period?.estado) || sessionStore.profile?.profile?.name == 'administrador'
)

onMounted(() => {
    getData()
})

const [loadingItems, callToFetchItems] = useFetchAndLoad()
const getData = () => {
    loadPeriodStatus()
    const fetch = async () => await callToFetchItems(getRecordsService(props.filterOae, sessionStore.user.rut))
    const success = (res) => {
        items.value = getRecordsAdapter(res)
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener registros:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const getColorState = (state) => {
    if (state == 'Borrado') return 'c_error'
    if (state == 'Completado') return 'c_success'
    if (state == 'Pendiente') return 'c_warning'
}

// Los selects muestran etiquetas; el filtro compara contra el valor real del registro.
const toFilterValue = (column, value) => {
    if (column === 'type_record_label') return labeltypereverse[value]
    if (column === 'digital') return value !== 'No'
    return value
}

const filterTable = (column, value) => {
    const index = selectFilters.value.findIndex((obj) => obj.column == column)
    if (value == '') {
        index != -1 && selectFilters.value.splice(index, 1)
    } else if (index == -1) {
        selectFilters.value.push({ column, value: toFilterValue(column, value) })
    } else {
        selectFilters.value[index].value = toFilterValue(column, value)
    }
}

const advancedFilters = [
    { name: 'digital', label: 'Estándar Ley TD', class: 'pl-0' },
    { name: 'level', label: 'Nivel de digitalización', class: '' },
    { name: 'type_record_label', label: 'Tipo de registro', class: 'pr-0' },
    { name: 'state', label: 'Estado', class: 'pl-0' },
]

const createNewRecord = () => {
    recordStore.setInfo({ ...recordStore.info, new_record: true, loading: true })
    router.push('/records/type')
}
</script>

<template>
    <DataTable
        :items="items"
        :headers="headers"
        :loading="loadingItems"
        :selectFilters="selectFilters"
        :hiddenColumns="['id']"
        :pageSizes="[50, 70, 100]"
        :initialItemsPerPage="50"
        :initialSortBy="[{ key: 'name', order: 'asc' }]"
        searchLabel="Ingresa el código o nombre de registro"
    >
        <template #filters>
            <v-expand-transition>
                <v-row v-show="showAdvancedFilters" class="px-0 ma-0 mt-2 justify-space-between">
                    <v-col v-for="filter in advancedFilters" :key="filter.name" cols="auto" sm="12" md="4" :class="filter.class">
                        <InputsSelect
                            class="mt-2"
                            :name="filter.name"
                            :event="filterTable"
                            :label="filter.label"
                            :columnValue="'name'"
                            :items="getSelectOptions(items, filter.name)"
                            :hideDetails="true"
                            :style="'max-width: 100%'"
                            :labelBold="false"
                        ></InputsSelect>
                    </v-col>
                </v-row>
            </v-expand-transition>
            <v-row v-show="!loadingItems" class="my-0 mt-2">
                <v-col class="py-0 px-7" sm="12">
                    <AdvancedFiltersToggle v-model="showAdvancedFilters" />
                </v-col>
            </v-row>
        </template>

        <template #item.code="{ item }">
            <div>{{ item.columns.code || '' }}</div>
        </template>
        <template #item.name="{ item }">
            {{ item.columns.name || '--' }}
        </template>
        <template #item.level="{ item }">
            {{ item.columns.level || '' }}
        </template>
        <template #item.type_record_label="{ item }">
            <v-chip :style="'font-size: ' + (sessionStore.size + 16) + 'px'" variant="outlined" color="c_primary">
                {{ labeltype[item.columns.type_record_label] }}
            </v-chip>
        </template>
        <template #item.state="{ item }">
            <v-chip
                :style="'font-size: ' + (sessionStore.size + 16) + 'px'"
                :class="'border-transparent bg-' + getColorState(item.columns.state)"
            >
                {{ item.columns.state }}
            </v-chip>
        </template>
        <template #item.actions="{ item }">
            <RecordActionsTable
                :reloadTable="getData"
                :status="item.columns.state"
                :item="item.columns"
                :habilitado="sessionStore.period?.habilitado"
            />
        </template>

        <template #empty>
            <v-col sm="12" class="border py-8" :style="'border-radius: 6px; min-height: 260px'">
                <div class="d-flex justify-center">
                    <img src="/img/open_folder.svg" alt="Imagen contenido" />
                </div>
                <div class="d-flex justify-center">
                    <v-card-text class="font-bold text-center">Por ahora no tienes registros</v-card-text>
                </div>
                <div class="d-flex justify-center" v-if="sessionStore.profile.profile.policies.includes('create_records')">
                    <InputsBtnPrimary v-if="canCreateRecord" :event="createNewRecord" icon="gridicons:add-outline"
                        >Crear registro</InputsBtnPrimary
                    >
                    <InputsBtnPrimaryDisabled v-else icon="gridicons:add-outline">Crear registro</InputsBtnPrimaryDisabled>
                </div>
            </v-col>
        </template>
    </DataTable>
</template>

<style lang="scss">
.table-search-input i {
    display: none;
}

th.v-data-table__td {
    background-color: var(--primary) !important;
    color: white !important;
}

.v-icon--size-default {
    font-size: calc(var(--v-icon-size-multiplier) * 1em);
}
</style>
