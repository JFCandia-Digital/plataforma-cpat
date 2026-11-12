<script setup>
import { Icon } from '@iconify/vue'
import { VDataTable } from 'vuetify/labs/VDataTable'
import { getUsersService } from '~/services/users/getUsers.service'
import UserActionsTable from './UserActionsTable.vue'
import { deleteUsersService } from '~/services/users/deleteUsers.service'
import { getUsersAdapter } from '~/adapters/users/getUsers.adapter'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'
import { getSelectOptionsInto, onFilterTable } from '~~/utils/table.utility'

const sessionStore = useSessionStore()
const router = useRouter()
const showAdvancedFilters = ref(false)

const [loading, callToFetch] = useFetchAndLoad()

// Data
const items = ref([])
const handleItems = ref([])
const deleteUserDialog = ref(false)
const selectedUser = ref(null)

//Filters
const textFilter = ref('')
const selectFilters = ref([])

//Pagination
const itemsPerPage = ref(10)
const numPage = ref(1)
const refresh = ref(0)

const createNewUser = () => {
    router.push('/management/userandprofile/newuser/')
    sessionStore.setRoute('/management/userandprofile/newuser/')
}

onMounted(() => {
    getData()
})

const pageCount = computed(() => {
    return Math.ceil(handleItems.value.length / itemsPerPage.value)
})

const getData = () => {
    const fetch = async () => await callToFetch(getUsersService())
    const success = (data) => {
        const formatData = getUsersAdapter(data.Items).filter((obj) => obj.status)
        items.value = formatData
        handleItems.value = formatData
        refresh.value++
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener registros de usuarios:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const headers = [
    { title: 'Nombres', sortable: true, key: 'full_name' },
    { title: 'Perfiles', sortable: true, key: 'profiles' },
    { title: 'Acciones', key: 'actions', sortable: false },
    { title: 'Nombre corto', key: 'short_name' },
    { title: 'Rut', key: 'rut' },
]

const filterTable = (column, value) => {
    const index = selectFilters.value.findIndex((obj) => obj.column == column)
    if (value == '') {
        index != -1 && selectFilters.value.splice(index, 1)
    } else {
        index == -1 ? selectFilters.value.push({ column, value }) : (selectFilters.value[index].value = value)
    }
    handleItems.value = onFilterTable(
        items.value,
        { textFilter: textFilter.value, selectFilters: selectFilters.value },
        'profiles'
    )
}
</script>

<template>
    <v-row justify="end" v-show="!loading" class="ma-0">
        <InputsBtnPrimary :icon="'gridicons:add-outline'" :event="createNewUser">Crear usuario</InputsBtnPrimary>
    </v-row>
    <v-row>
        <v-col class="px-3 py-0">
            <v-text-field
                class="table-search-input"
                v-model="textFilter"
                @update:modelValue="filterTable"
                color="c_primary"
                hide-details
                base-color="c_primary"
                clearable
                rounded="false"
                density="comfortable"
                clear-icon="mdi:mdi-close"
                append-inner-icon="mdi:mdi-magnify"
                label="Ingresa el nombre"
                variant="outlined"
                :outlined="true"
            ></v-text-field>
        </v-col>
    </v-row>
    <v-expand-transition>
        <v-row v-show="showAdvancedFilters" class="px-0 ma-0 mt-6">
            <v-col cols="auto" sm="12" md="6" class="pa-0 pr-1">
                <InputsAutocomplete
                    :name="'oae'"
                    :event="filterTable"
                    :label="'Institución'"
                    :items="getSelectOptionsInto(items, 'oae')"
                    :columnValue="'name'"
                    :hideDetails="true"
                    :style="'max-width: 100%'"
                    :labelBold="false"
                    class="no-bold"
                ></InputsAutocomplete>
            </v-col>
            <v-col cols="auto" sm="12" md="6" class="pa-0 pl-2">
                <InputsSelect
                    :name="'profile'"
                    :event="filterTable"
                    :label="'Perfil'"
                    :columnValue="'name'"
                    :items="getSelectOptionsInto(items, 'profile')"
                    :hideDetails="true"
                    :style="'max-width: 100%'"
                    :labelBold="false"
                ></InputsSelect>
            </v-col>
        </v-row>
    </v-expand-transition>
    <v-expand-transition>
        <v-row v-show="!loading" class="mt-4 mb-2">
            <v-col class="py-0 px-4" sm="12">
                <InputsBtnTerciary
                    v-if="!showAdvancedFilters"
                    :event="
                        () => {
                            showAdvancedFilters = true
                        }
                    "
                    :type="'c_terciary'"
                    :icon="'ion:filter-sharp'"
                    >Filtros avanzados</InputsBtnTerciary
                >
                <InputsBtnTerciary
                    v-if="showAdvancedFilters"
                    :event="
                        () => {
                            showAdvancedFilters = false
                        }
                    "
                    :type="'c_terciary'"
                    :icon="'material-symbols:filter-list-off'"
                    >Ocultar filtros
                </InputsBtnTerciary>
            </v-col>
        </v-row>
    </v-expand-transition>
    <v-row>
        <v-col>
            <p v-show="!loading" style="text-align: end">
                Mostrando {{ (numPage - 1) * itemsPerPage + 1 }} -
                {{ numPage * itemsPerPage > handleItems.length ? handleItems.length : numPage * itemsPerPage }}
                de {{ handleItems.length }}
            </p>
        </v-col>
    </v-row>
    <v-row v-show="!loading">
        <v-col class="px-3 py-0">
            <v-data-table
                :style="'font-size: ' + (sessionStore.size + 16) + 'px'"
                :headers="headers"
                v-model:page="numPage"
                no-data-text="No hay datos disponibles"
                :items="handleItems"
                color="c_primary"
                :items-per-page="itemsPerPage"
                class="elevation-0 text-text"
            >
                <template v-slot:headers="{ columns, isSorted, toggleSort }">
                    <tr :class="'text-white'">
                        <template v-for="column in columns" :key="column.key">
                            <td
                                v-if="
                                    column.key != 'short_name' &&
                                    column.key != 'rut' &&
                                    column.key != 'oae_id' &&
                                    column.key != 'profile_id'
                                "
                                :style="'background-color: var(--tableHeader) !important'"
                            >
                                <span
                                    class="mr-2 cursor-pointer w-100"
                                    :class="column.key == 'actions' ? ' inline-flex items-center justify-center' : ''"
                                    tabindex="0"
                                    role="button"
                                    @click="() => toggleSort(column)"
                                    @keydown.enter="() => toggleSort(column)"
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

                <template v-slot:item.full_name="{ item }">
                    <v-col class="inline-flex items-center px-0" style="min-width: 200px">
                        <v-avatar class="ma-0 mr-3" color="avatarBg" size="x-small">
                            <v-card-text
                                class="text-title"
                                :style="'font-size: ' + (sessionStore.size + 11) + 'px; font-weight: 500; margin-top: 2px'"
                                >{{ item.columns.short_name }}</v-card-text
                            ></v-avatar
                        >
                        <div>{{ item.columns.full_name }}</div>
                    </v-col>
                </template>

                <template v-slot:item.profiles="{ item }" class="flex" style="max-width: 300px">
                    <template v-for="(profile, index) of item.columns.profiles" :key="index">
                        <TextsChipSection class="ma-1">
                            <div style="font-size: 12px">
                                {{ profile.oae + ' - ' + profile.profile }}
                            </div>
                        </TextsChipSection>
                    </template>
                </template>

                <template v-show="false" v-slot:item.short_name>
                    <div class="hidden"></div>
                </template>
                <template v-show="false" v-slot:item.rut>
                    <div class="hidden"></div>
                </template>

                <template v-slot:item.actions="{ item }">
                    <UserActionsTable :reloadTable="getData" :item="item.columns" />
                </template>
                <template v-slot:bottom>
                    <v-row class="mt-2 pb-6">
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
                                menu-icon="mdi:mdi-chevron-down"
                                no-data-text="No hay registros"
                                @update:model-value="((itemsPerPage = parseInt($event, 10)), (numPage = 1), refresh++)"
                            ></v-select>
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

.avatar {
    display: flex;
    justify-content: center;
    align-items: center;
    width: 24px;
    height: 24px;
    background-color: #bfeeff;
    color: #00135a;
    font-size: 12px;
    font-weight: 700;
    border-radius: 50%;
    margin: 0 8px 0 0;
}

.v-table__wrapper {
    overflow: hidden;
}

.v-data-table__td.v-data-table-column--align-start:has(> .hidden) {
    padding: 0 !important;
    margin: 0 Im !important;
}

.select .v-label {
    font-weight: 400 !important;
}
</style>
