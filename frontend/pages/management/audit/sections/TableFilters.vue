<script setup>
import { getNoInstitutionsService } from '~/services/users/getInstitutions.service'
import { getRegistersService } from '~/services/audit/getRegisters.service'
import { useSessionStore } from '~/stores/session.store'
import { useAlertsStore } from '~/stores/alerts.store'
import { useRouter } from '#imports'
import { patchInstructionService } from '~/services/contents/patchInstruction.service'
import moment from '~/utils/customMoment'
import { Icon } from '@iconify/vue'

const sessionStore = useSessionStore()
const [loadingData, callToFetchData] = useFetchAndLoad()
const router = useRouter()
const itemsPerPage = ref(10)
const numPage = ref(1)
const alertsStore = useAlertsStore()
const refresh = ref(0)
const items = ref([])
const pagdata = ref(1)
const totalregs = ref()

const institutionsList = ref([])

const sectionFilter = ref('')
const registerFilter = ref('')
const props = defineProps({
    params: { type: Object },
})
const emit = defineEmits(['updateParams'])

const getData = () => {
    const fetch = async () => await callToFetchData(getRegistersService(props.params))
    const success = (res) => {
        totalregs.value = res.cantidad.cantidad_registros
        items.value = res.data
        refresh.value++
    }

    const failed = (err) => {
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
                text: 'No se han podido obtener los registros',
            })
        }
        throw 'ERROR: No se han podido obtener los registros:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const hasPermissionViewAudit = () => {
    //TODO: validar permiso de ver auditoria
    return (
        sessionStore.profile.profile.policies.includes('edit_team') || sessionStore.profile.profile.policies.includes('view_team')
    )
}

const viewAudit = (item) => {
    router.push('/management/audit/detail/' + item.columns.id)
    sessionStore.setRoute('/management/audit/detail/' + item.columns.id)
}

const headers = [
    { title: 'Id', sortable: true, key: 'id' },
    { title: 'Sección', sortable: true, key: 'seccion' },
    { title: 'Registro afectado', sortable: true, key: 'registro_afectado' },
    { title: 'Institución', key: 'institucion' },
    { title: 'Fecha de evento', key: 'fecha_creacion' },
    { title: 'Acciones', key: 'actions', sortable: false },
]

onMounted(() => {
    getData()

    // handleItems()
})

const paginationChangeHandler = (input) => {
    emit('updateParams', { ultimo_reg: (input - 1) * itemsPerPage.value })

    getData()
    pagdata.value = input
}

const handleSort = (isSort, order, column) => {
    if (isSort) {
        emit('updateParams', {
            order_by: column == 'institucion' ? 'institucion_id' : column,
            order_dir: order == '$sortAsc' ? 'asc' : 'desc',
        })
    } else {
        emit('updateParams', { order_by: undefined, order_dir: undefined })
    }

    getData()
}

const sortColumn = (column, toggleSort, isSorted, getSortIcon) => {
    toggleSort(column)
    handleSort(isSorted(column), getSortIcon(column), column.key)
}
</script>

<template>
    <v-row>
        <v-col class="px-3 py-0">
            <v-data-table
                :style="'font-size: ' + (sessionStore.size + 16) + 'px'"
                :headers="headers"
                v-model:page="numPage"
                :items="items"
                color="c_primary"
                :items-per-page="itemsPerPage"
                class="elevation-0 text-text"
                no-data-text="No hay datos disponibles"
                :loading="loadingData"
            >
                <template v-slot:headers="{ columns, isSorted, toggleSort, getSortIcon }">
                    <tr :class="'text-white'">
                        <template v-for="column in columns" :key="column.key">
                            <td :style="'background-color: var(--tableHeader) !important'">
                                <span
                                    class="mr-2 cursor-pointer w-100"
                                    :class="column.key == 'actions' ? ' inline-flex items-center justify-center' : ''"
                                    tabindex="0"
                                    role="button"
                                    @click="() => sortColumn(column, toggleSort, isSorted, getSortIcon)"
                                    @keydown.enter="() => sortColumn(column, toggleSort, isSorted, getSortIcon)"
                                >
                                    {{ column.title }}
                                </span>
                                <template v-if="isSorted(column)">
                                    <Icon icon="mi:sort"></Icon>
                                </template>
                            </td>
                        </template>
                    </tr>
                </template>

                <template v-slot:item.fecha_creacion="{ item }">
                    <div>
                        {{ moment.utc(item.columns.fecha_creacion).format('DD-MM-YYYY HH:mm') }}
                    </div>
                </template>

                <template v-slot:item.actions="{ item }">
                    <InputsBtnTerciaryIcon
                        v-if="hasPermissionViewAudit"
                        icon="mdi:text-box-search-outline"
                        :event="() => viewAudit(item)"
                        :size="'x-small'"
                    />
                </template>
                <template v-slot:bottom>
                    <v-row class="mt-2 mb-2">
                        <v-col></v-col>
                        <v-col cols="auto" class="inline-flex items-center gap-10" align-self="end">
                            <TextsTextSection>Mostrar</TextsTextSection>
                            <v-select
                                :model-value="itemsPerPage"
                                class="pa-2 pagination-select"
                                :items="[10, 15, 25, 50]"
                                density="compact"
                                hide-details
                                variant="outlined"
                                no-data-text="No hay registros"
                                menu-icon="mdi:mdi-chevron-down"
                                @update:model-value="
                                    ((itemsPerPage = parseInt($event, 10)),
                                    (numPage = 1),
                                    emit('updateParams', { regs_pagina: itemsPerPage }),
                                    getData())
                                "
                            ></v-select>

                            <v-pagination
                                @update:model-value="(input) => paginationChangeHandler(input)"
                                :model-value="pagdata"
                                :value="1"
                                :length="Math.floor(totalregs / itemsPerPage)"
                                :total-visible="6"
                                circle
                            ></v-pagination>
                        </v-col>
                    </v-row>
                </template>
            </v-data-table>
        </v-col>
    </v-row>
</template>

<style lang="scss">
@use './settings';
</style>
