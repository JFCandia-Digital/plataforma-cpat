<script setup>
import { Icon } from '@iconify/vue'
import { VDataTable } from 'vuetify/labs/VDataTable'
import { getUserbyIdService } from '~/services/users/getUserbyId.service'
import { getProfilesTableAdapter } from '~/adapters/users/getProfilesTable.adapter'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'
import ProfileActionsTable from './ProfileActionsTable.vue'

const sessionStore = useSessionStore()
const route = useRoute()
const user_id = ref(route.params?.user_id)
const cannotDelete = ref(false)

// Data
const items = ref([])

//Pagination
const itemsPerPage = ref(10)
const numPage = ref(1)
const refresh = ref(0)

onMounted(() => {
    getUserData()

    const profileLogued = sessionStore.currentProfile.name
    const rutLogued = sessionStore.currentUser.rut

    if (rutLogued === parseInt(user_id.value) && profileLogued == 'coordinador_de_transformacion_digital') {
        cannotDelete.value = true
    }
})

const [loading, callToFetch] = useFetchAndLoad()
const getUserData = () => {
    const fetch = async () => await callToFetch(getUserbyIdService(user_id.value))
    const success = (res) => {
        items.value = getProfilesTableAdapter(res.roles).filter((obj) => obj.oae_id == sessionStore.profile.oae_id)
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
                text: 'No se han podido obtener el usuario por rut',
            })
        }
        throw 'ERROR: No se han podido obtener el usuario por rut:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const headers = [
    { title: 'Perfil', sortable: true, key: 'perfil' },
    { title: 'Institución', sortable: true, key: 'oae' },
    { title: 'Acciones', key: 'actions', sortable: false },
    { title: 'oae_id', key: 'oae_id' },
    { title: 'perfil_id', key: 'perfil_id' },
]
</script>

<template>
    <v-row>
        <v-col>
            <p v-show="!loading" style="text-align: end">
                Mostrando {{ (numPage - 1) * itemsPerPage + 1 }} -
                {{ numPage * itemsPerPage > items.length ? items.length : numPage * itemsPerPage }}
                de {{ items.length }}
            </p>
        </v-col>
    </v-row>
    <v-row>
        <v-col>
            <v-data-table
                :style="'font-size: ' + (sessionStore.size + 16) + 'px'"
                :headers="headers"
                v-model:page="numPage"
                :items="items"
                color="c_primary"
                :items-per-page="itemsPerPage"
                class="elevation-0 text-text"
                no-data-text="No hay datos disponibles"
            >
                <template v-slot:headers="{ columns, isSorted, toggleSort }">
                    <tr :class="'text-white'">
                        <template v-for="column in columns" :key="column.key">
                            <td
                                v-if="column.key != 'oae_id' && column.key != 'perfil_id'"
                                style="background-color: var(--tableHeader) !important"
                                :style="column.key == 'actions' ? 'width: 90px !important' : ''"
                            >
                                <span
                                    :class="column.key == 'actions' ? ' inline-flex items-center justify-center' : ''"
                                    class="mr-2 cursor-pointer"
                                    @click="() => toggleSort(column)"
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

                <template v-slot:item.perfil="{ item }">
                    {{ item.columns.perfil || '--' }}
                </template>

                <template v-slot:item.oae="{ item }">
                    {{ item.columns.oae || '--' }}
                </template>

                <template v-show="false" v-slot:item.perfil_id><div class="hidden"></div></template>
                <template v-show="false" v-slot:item.oae_id><div class="hidden"></div></template>

                <template v-slot:item.actions="{ item }">
                    <ProfileActionsTable v-if="!cannotDelete" :reloadTable="getUserData" :item="item.columns" />
                </template>
            </v-data-table>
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

.v-data-table__td.v-data-table-column--align-start:has(> .hidden) {
    padding: 0 !important;
    margin: 0 Im !important;
}

.v-table__wrapper {
    overflow: hidden;
}

.v-data-table-footer {
    visibility: hidden;
}
</style>
