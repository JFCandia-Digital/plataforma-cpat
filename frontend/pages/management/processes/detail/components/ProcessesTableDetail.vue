<script setup>
import { Icon } from '@iconify/vue'
import { VDataTable } from 'vuetify/labs/VDataTable'
import { getPeriodsOaesDetailAdapter } from '~/adapters/periods/getPeriodsOaesDetail.adapter'
import { getPeriodsOaesDetailService } from '~/services/periods/getPeriodsOaesDetail.service'
import { patchPeriodService } from '~/services/periods/periods.service'
import { patchPeriodsOaesDetailService } from '~/services/periods/patchPeriodsOaesDetail.service'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'
import { getSelectOptions, onFilterTable } from '~~/utils/table.utility'
import { useAlertsStore } from '~/stores/alerts.store'

const props = defineProps({
    processId: { type: Number },
    setPeriodName: { type: Function },
})

const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()

// Show components
const refreshTable = ref(0)
const showDialog = ref(false)

// Data
const items = ref([])
const handleItems = ref([])
const selectedId = ref('')

// Filters
const textFilter = ref('')
const selectFilters = ref([])

// Pagination
const itemsPerPage = ref(10)
const numPage = ref(1)
const refreshPagination = ref(0)

onMounted(() => {
    getData()
})

const pageCount = computed(() => {
    return Math.ceil(handleItems.value.length / itemsPerPage.value)
})

const [loadingItems, callToFetchItems] = useFetchAndLoad()
const getData = () => {
    const fetch = async () =>
        await callToFetchItems(getPeriodsOaesDetailService(sessionStore.profile.oae_id, sessionStore.user.rut, props.processId))
    const success = (res) => {
        const data = getPeriodsOaesDetailAdapter(res.Items)
        items.value = data
        handleItems.value = data
        refreshPagination.value++
        data.length && props.setPeriodName(data[0].period_name)
    }
    const failed = (err) => {
        throw 'ERROR: No se ha podido obtener el detalle del proceso:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const headers = [
    { title: 'Id', align: 'start', key: 'oae_id' },
    { title: 'Institución', key: 'oae' },
    { title: 'Ministerio', key: 'ministerio' },
    { title: 'Estado', key: 'state' },
    { title: 'Acciones', key: 'actions', sortable: false },
    { title: 'habilitado', key: 'enabled' },
    { title: 'estado_id', key: 'state_id' },
]

const filterTable = (column, value) => {
    const index = selectFilters.value.findIndex((obj) => obj.column == column)
    if (value == '') {
        index != -1 && selectFilters.value.splice(index, 1)
    } else {
        index == -1 ? selectFilters.value.push({ column, value }) : (selectFilters.value[index].value = value)
    }
    handleItems.value = onFilterTable(items.value, {
        textFilter: textFilter.value,
        selectFilters: selectFilters.value,
    })
}

const [loadingTogglePeriod, callToFetchTogglePeriod] = useFetchAndLoad()

const togglePeriod = (oae_id, habilitado) => {
    const togglePeriodData = {
        habilitado: habilitado,
        oae_id: oae_id,
        estado: habilitado ? 'Habilitado por la DGD' : 'Cerrado por la DGD',
    }
    // console.log(props.processId)
    const fetch = async () => await callToFetchTogglePeriod(patchPeriodService(props.processId, oae_id))
    const success = (res) => {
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
        if (err?.response && err.response?.data) {
            Object.keys(err.response.data).map((obj) => {
                alertsStore.setAlert({
                    type: 'failed',
                    text: err.response.data[obj],
                })
            })
        } else {
            alertsStore.setAlert({
                type: 'failed',
                text: 'Ha habido un error al actualizar la institución ' + oae_id,
            })
        }
        throw 'ERROR: No se ha podido cambiar el status del periodo:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <v-row>
        <v-col class="py-0 mb-2">
            <v-text-field
                class="table-search-input my-2"
                v-model="textFilter"
                @update:modelValue="filterTable"
                color="c_primary"
                hide-details
                base-color="darkText"
                clearable
                rounded="false"
                density="comfortable"
                clear-icon="mdi:mdi-close"
                append-inner-icon="mdi:mdi-magnify"
                variant="outlined"
                :outlined="true"
                label="Ingresa nombre de la institución y/o ministerio"
            ></v-text-field>
        </v-col>
    </v-row>
    <v-row>
        <v-col>
            <p v-show="items.length" style="text-align: end">
                Mostrando {{ (numPage - 1) * itemsPerPage + 1 }} -
                {{ numPage * itemsPerPage > handleItems.length ? handleItems.length : numPage * itemsPerPage }}
                de
                {{ handleItems.length }}
            </p>
        </v-col>
    </v-row>
    <v-row v-show="items.length" class="mb-5" :key="refreshTable">
        <v-col>
            <v-data-table
                :style="'font-size: ' + (sessionStore.size + 16) + 'px'"
                :headers="headers"
                v-model:page="numPage"
                :items="handleItems"
                color="c_primary"
                :items-per-page="itemsPerPage"
                class="elevation-0 text-text"
                no-data-text="No hay datos disponibles"
            >
                <template v-slot:headers="{ columns, isSorted, toggleSort }">
                    <tr :class="'text-white'">
                        <template v-for="column in columns" :key="column.key">
                            <td
                                v-if="!['enabled', 'state_id'].includes(column.key)"
                                :class="column.key"
                                :style="'background-color: var(--tableHeader) !important'"
                            >
                                <span
                                    :class="column.key == 'actions' ? ' w-100 pr-2 inline-flex items-center justify-center' : ''"
                                    class="mr-2 cursor-pointer"
                                    @click="() => toggleSort(column)"
                                    >{{ column.title }}</span
                                >
                                <template v-if="isSorted(column)">
                                    <Icon icon="mi:sort"></Icon>
                                </template>
                            </td>
                        </template>
                    </tr>
                </template>
                <template v-slot:item.oae_id="{ item }">
                    {{ item.columns.oae_id }}
                </template>
                <template v-slot:item.oae="{ item }">
                    {{ item.columns.oae || '--' }}
                </template>
                <template v-slot:item.ministerio="{ item }">
                    {{ item.columns.ministerio || '--' }}
                </template>
                <template v-slot:item.state="{ item }">
                    <div class="w-100 inline-flex" :style="'min-width: 160px'">
                        <TextsChipSection v-show="item.columns.state && item.columns.state != ''">
                            {{ item.columns.state }}
                        </TextsChipSection>
                    </div>
                </template>

                <template v-show="false" v-slot:item.enabled>
                    <div class="hidden"></div>
                </template>
                <template v-show="false" v-slot:item.state_id>
                    <div class="hidden"></div>
                </template>

                <template v-slot:item.actions="{ item }">
                    <div class="w-100 inline-flex justify-center">
                        <InputsBtnPrimary
                            :event="
                                () => {
                                    showDialog = true
                                    selectedId = item.columns.oae_id
                                }
                            "
                            v-if="[1, 3, 6].includes(item.columns.state_id)"
                        >
                            Cerrar proceso
                        </InputsBtnPrimary>
                        <InputsBtnSecondary :event="() => togglePeriod(item.columns.oae_id, true)" :size="'small'" v-else>
                            Abrir proceso
                        </InputsBtnSecondary>
                    </div>
                </template>
                <template v-slot:bottom>
                    <v-row v-show="handleItems.length >= 5" class="mt-5">
                        <v-col></v-col>
                        <v-col cols="auto" class="inline-flex items-center gap-10" align-self="end">
                            <TextsTextSection>Mostrar</TextsTextSection>
                            <InputsSelect
                                :name="'pagination'"
                                :event="
                                    (name, value) => {
                                        itemsPerPage = parseInt(value)
                                        numPage = 1
                                    }
                                "
                                :value="itemsPerPage.toString()"
                                :columnName="'value'"
                                :columnValue="'value'"
                                :items="[{ value: '10' }, { value: '15' }, { value: '25' }, { value: '50' }]"
                                :hideDetails="true"
                                :clereable="false"
                                :style="'max-width: 100%'"
                            ></InputsSelect>
                            <p>
                                Mostrando {{ (numPage - 1) * itemsPerPage + 1 }} -
                                {{ numPage * itemsPerPage > handleItems.length ? handleItems.length : numPage * itemsPerPage }}
                                de
                                {{ handleItems.length }}
                            </p>
                            <v-pagination
                                v-show="handleItems.length > itemsPerPage"
                                :key="refreshPagination"
                                class="pagination-page"
                                rounded="0"
                                :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
                                v-model="numPage"
                                :length="pageCount"
                                :total-visible="7"
                            ></v-pagination>
                        </v-col>
                    </v-row>
                </template>
            </v-data-table>
        </v-col>
    </v-row>
    <v-row v-show="!items.length" class="mb-5 mx-0">
        <v-col v-if="loadingItems" sm="12" class="border py-8" :style="'border-radius: 6px; min-height: 180px'">
            <div class="flex justify-center items-center h-100">
                <v-progress-circular indeterminate color="c_primary"></v-progress-circular>
            </div>
        </v-col>
    </v-row>
    <v-dialog v-model="showDialog" width="560">
        <v-card class="py-2 text-text">
            <v-card-text :style="'font-size: 18px !important; font-weight: 500;'"> Cerrar proceso </v-card-text>
            <v-divider></v-divider>
            <v-card-text class="mt-8 w-100 text-center py-1" style="font-size: 16px">
                ¿Estás seguro de que deseas cerrar el proceso para esta institución?
            </v-card-text>
            <v-card-text :style="'font-size: 14px'" class="w-100 text-center py-1">
                {{ props.item?.profile }}
            </v-card-text>
            <v-card-text :style="'font-size: 14px'" class="mb-8 w-100 text-center py-1">
                {{ props.item?.oae }}
            </v-card-text>
            <v-card-actions>
                <v-spacer></v-spacer>
                <InputsBtnSecondary style="border: none; box-shadow: initial" class="px-4" :event="() => (showDialog = false)">
                    Cancelar
                </InputsBtnSecondary>
                <InputsBtnPrimary class="px-4" :event="() => togglePeriod(selectedId, false)"> Cerrar proceso </InputsBtnPrimary>
            </v-card-actions>
        </v-card>
    </v-dialog>
</template>

<style lang="scss">
@use './settings';

.activo {
    width: 100px;
}

.estado {
    width: 195px;
}

.table-search-input .v-field__outline {
    --v-field-border-width: 2px;
    --v-field-border-opacity: 1;
}

.table-search-input .v-field__outline__start,
.table-search-input .v-field__outline__end,
.pagination-select .v-field__outline__start,
.pagination-select .v-field__outline__end {
    border-radius: 0 0 0 0 !important;
}

.table-search-input .v-icon {
    color: var(--primary);
    opacity: 1;
}

.pagination-select .v-field__outline {
    --v-field-border-opacity: 1;
}

.pagination-page .v-pagination__item.v-pagination__item--is-active {
    background-color: var(--primary);
    color: white;
}

.pagination-page .v-pagination__item {
    color: var(--primary);
    border-bottom: 1px solid var(--primary);
}

.v-data-table__td.v-data-table-column--align-start:has(> .hidden) {
    padding: 0 !important;
    margin: 0 !important;
}

.v-table__wrapper {
    overflow: hidden;
}
</style>
