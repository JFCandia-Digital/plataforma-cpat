<script setup>
import { Icon } from '@iconify/vue'
import { VDataTable } from 'vuetify/labs/VDataTable'
import { getTeamService } from '~/services/team/getTeam.service'
import TeamActionsTable from './TeamActionsTable.vue'
import { getTeamAdapter } from '~/adapters/team/getTeam.adapter'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'
import { useAlertsStore } from '~/stores/alerts.store'
import { onFilterTable } from '~~/utils/table.utility'
import { useRouter } from '#imports'

const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()
const router = useRouter()

// Data
const items = ref([])
const handleItems = ref([])
//Filters
const textFilter = ref('')
const selectFilters = ref([])

//Pagination
const itemsPerPage = ref(5)
const numPage = ref(1)
const refresh = ref(0)

const pageCount = computed(() => {
    return Math.ceil(handleItems.value.length / itemsPerPage.value)
})

onMounted(() => {
    if ([2, 3, 4, 8].includes(sessionStore.profile?.profile?.profile_id)) getData()
})

const [loadingTeamData, callToFetchTeamData] = useFetchAndLoad()
const getData = () => {
    const fetch = async () => await callToFetchTeamData(getTeamService(sessionStore.profile.oae_id, sessionStore.user.rut))
    const success = (data) => {
        const formatData = getTeamAdapter(data.Items)
        const _formData = formatData.filter((item) => ![1, 6, 7].includes(item.perfil_id))
        items.value = _formData
        handleItems.value = _formData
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
                text: 'No se han podido obtener registros de equipos de trabajo',
            })
        }
        throw 'ERROR: No se han podido obtener registros de equipos de trabajo:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const headers = [
    { title: 'Rut', align: 'start', sortable: true, key: 'rut' },
    { title: 'Nombre', sortable: true, key: 'nombres' },
    { title: 'Perfil', sortable: true, key: 'perfil_etiqueta' },
    { title: 'Acciones', key: 'actions', sortable: false },
    { title: 'apellidos', key: 'apellidos' },
    { title: 'perfil_id', sortable: true, key: 'perfil_id' },
]

// Se llama desde el buscador; vuelve a la primera página para que se vean los resultados.
const filterTable = () => {
    handleItems.value = onFilterTable(items.value, {
        textFilter: textFilter.value,
        selectFilters: selectFilters.value,
    })
    numPage.value = 1
    refresh.value++
}

const addUserTeam = () => {
    router.push('/team/newuser')
    sessionStore.setRoute('/team/newuser')
}
</script>

<template>
    <v-row>
        <v-col class="py-0">
            <v-text-field
                class="table-search-input mt-2 mb-5"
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
                label="Busca por nombre, perfil o rut"
                variant="outlined"
                :outlined="true"
            ></v-text-field>
        </v-col>
    </v-row>
    <v-row justify="space-between" v-if="sessionStore.profile.profile.policies.includes('create_team')">
        <v-col cols="auto"> </v-col>
        <v-col cols="auto">
            <InputsBtnPrimary :disabled="loadingOaes" :icon="'gg:add'" :event="addUserTeam"> Agregar usuario </InputsBtnPrimary>
        </v-col>
    </v-row>
    <v-row>
        <v-col>
            <p v-show="!loadingTeamData" style="text-align: end">
                Mostrando {{ (numPage - 1) * itemsPerPage + 1 }} -
                {{ numPage * itemsPerPage > handleItems.length ? handleItems.length : numPage * itemsPerPage }}
                de {{ handleItems.length }}
            </p>
        </v-col>
    </v-row>
    <v-row class="my-4" v-show="!loadingTeamData">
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
                                v-if="column.key != 'apellidos' && column.key != 'perfil_id'"
                                :style="'background-color: var(--tableHeader) !important'"
                            >
                                <span
                                    :class="column.key == 'actions' ? ' inline-flex items-center justify-center' : ''"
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

                <template v-slot:item.rut="{ item }">
                    <div :style="'min-width: 120px'">
                        {{ item.columns.rut || '--' }}
                    </div>
                </template>

                <template v-slot:item.nombres="{ item }">
                    <div :style="'min-width: 120px'">
                        {{ item.columns.nombres + ' ' + item.columns.apellidos || '--' }}
                    </div>
                </template>

                <template v-slot:item.perfil_etiqueta="{ item }">
                    <div :style="'min-width: 120px'">
                        {{ item.columns.perfil_etiqueta || '--' }}
                    </div>
                </template>

                <template v-slot:item.actions="{ item }">
                    <TeamActionsTable
                        :disabled="
                            item.columns.rut == sessionStore.user.rut &&
                            item.columns.perfil_etiqueta == sessionStore.profile.profile.label
                        "
                        :reloadTable="getData"
                        :item="item.columns"
                    />
                </template>

                <template v-show="false" v-slot:item.apellidos><div class="hidden"></div></template>
                <template v-show="false" v-slot:item.perfil_id><div class="hidden"></div></template>
                <template v-slot:bottom>
                    <v-row v-if="handleItems.length > 5" class="mt-2">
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
                                :items="[{ value: '5' }, { value: '10' }, { value: '15' }, { value: '25' }, { value: '50' }]"
                                :hideDetails="true"
                                :clereable="false"
                                :style="'max-width: 100%'"
                            ></InputsSelect>
                            <p>
                                Mostrando {{ (numPage - 1) * itemsPerPage + 1 }} -
                                {{ numPage * itemsPerPage > handleItems.length ? handleItems.length : numPage * itemsPerPage }}
                                de {{ handleItems.length }}
                            </p>
                            <v-pagination
                                :key="refresh"
                                class="pagination-page"
                                rounded="0"
                                density="compact"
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
    <v-row v-show="!items.length" class="mb-5 mt-7 mx-0">
        <v-col v-if="loadingTeamData" sm="12" class="border py-8" :style="'border-radius: 6px; min-height: 180px'">
            <div class="flex justify-center items-center h-100">
                <v-progress-circular indeterminate color="c_primary"></v-progress-circular>
            </div>
        </v-col>
    </v-row>
</template>

<style lang="scss">
@use './settings';

.table-search-input .v-field__outline {
    --v-field-border-width: 2px;
    --v-field-border-opacity: 1;
}

.table-search-input .v-field__outline__start,
.table-search-input .v-field__outline__end,
.filter-select .v-field__outline__start,
.filter-select .v-field__outline__end,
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

.v-table__wrapper {
    overflow: hidden;
}

.v-data-table__td.v-data-table-column--align-start:has(> .hidden) {
    padding: 0 !important;
    margin: 0 Im !important;
}
</style>
