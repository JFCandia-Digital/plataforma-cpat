<script setup>
import { Icon } from '@iconify/vue'
import { VDataTable } from 'vuetify/labs/VDataTable'
import { getProfilesService } from '~/services/users/getProfiles.service'
import { getProfilesAdapter } from '~/adapters/users/getProfiles.adapter'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'
import ProfileActionsTable from './ProfileActionsTable.vue'

const sessionStore = useSessionStore()
const [loading, callToFetch] = useFetchAndLoad()

// Data
const items = ref([])
const handleItems = ref([])

//Pagination
const itemsPerPage = ref(8)
const numPage = ref(1)
const refresh = ref(0)

onMounted(() => {
    getData()
})

const pageCount = computed(() => {
    return Math.ceil(handleItems.value.length / itemsPerPage.value)
})

const getData = () => {
    const fetch = async () => await callToFetch(getProfilesService())
    const success = (data) => {
        const formatData = getProfilesAdapter(data.Items)
        items.value = formatData
        handleItems.value = formatData
        refresh.value++
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido obtener perfiles:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const headers = [
    { title: 'Perfil', align: 'start', sortable: true, key: 'label' },
    { title: 'Descripción', key: 'description', sortable: true },
    { title: 'Editar permisos', key: 'actions', sortable: false },
    { title: 'id', key: 'profile_id', sortable: false },
    { title: 'name', key: 'name', sortable: false },
    { title: 'policies', key: 'policies', sortable: false },
]
</script>

<template>
    <v-row class="mt-5" v-if="!loading">
        <v-col class="pa-0">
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
                                v-if="column.key != 'name' && column.key != 'profile_id' && column.key != 'policies'"
                                :class="column.key == 'actions' ? 'actions' : ''"
                                :style="'background-color: var(--tableHeader) !important'"
                            >
                                <span class="mr-2 cursor-pointer" @click="() => toggleSort(column)">{{ column.title }}</span>
                                <template v-if="isSorted(column)">
                                    <Icon icon="mi:sort"></Icon>
                                </template>
                            </td>
                        </template>
                    </tr>
                </template>

                <template v-slot:item.label="{ item }">
                    {{ item.columns.label || '--' }}
                </template>

                <template v-slot:item.description="{ item }">
                    {{ item.columns.description || '--' }}
                </template>

                <template v-show="false" v-slot:item.profile_id><div class="hidden"></div></template>
                <template v-show="false" v-slot:item.name><div class="hidden"></div></template>
                <template v-show="false" v-slot:item.policies><div class="hidden"></div></template>

                <template v-slot:item.actions="{ item }">
                    <ProfileActionsTable :reloadTable="getData" v-show="item.columns.state != 'Borrado'" :item="item.columns" />
                </template>
            </v-data-table>
        </v-col>
    </v-row>
    <v-row v-show="!items.length" class="mb-5 mx-0">
        <v-col v-if="loading" sm="12" class="border py-8" :style="'border-radius: 6px; min-height: 180px'">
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
    /*     --v-field-border-width: 1px !important;
 */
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

.v-data-table-footer {
    visibility: hidden;
}

.actions {
    width: 160px;
}
</style>
