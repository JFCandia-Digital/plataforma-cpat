<script setup>
import AdvancedFiltersToggle from '~/components/management/AdvancedFiltersToggle.vue'
import DataTable from '~/components/management/DataTable.vue'
import { getUsersService } from '~/services/users/getUsers.service'
import UserActionsTable from './UserActionsTable.vue'
import { getUsersAdapter } from '~/adapters/users/getUsers.adapter'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'
import { getSelectOptionsInto, onFilterTable } from '~~/utils/table.utility'

const sessionStore = useSessionStore()
const router = useRouter()
const [loading, callToFetch] = useFetchAndLoad()

const showAdvancedFilters = ref(false)
const items = ref([])
const selectFilters = ref([])

const headers = [
    { title: 'Nombres', sortable: true, key: 'full_name' },
    { title: 'Perfiles', sortable: true, key: 'profiles' },
    { title: 'Acciones', key: 'actions', sortable: false },
    { title: 'Nombre corto', key: 'short_name' },
    { title: 'Rut', key: 'rut' },
]

onMounted(() => {
    getData()
})

const getData = () => {
    const fetch = async () => await callToFetch(getUsersService())
    const success = (data) => {
        items.value = getUsersAdapter(data.Items).filter((obj) => obj.status)
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido obtener registros de usuarios:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

// Los filtros Institución/Perfil buscan dentro de la lista `profiles` de cada usuario.
const filterUsers = (data, filters) => onFilterTable(data, filters, 'profiles')

const filterTable = (column, value) => {
    const index = selectFilters.value.findIndex((obj) => obj.column == column)
    if (value == '') {
        index != -1 && selectFilters.value.splice(index, 1)
    } else {
        index == -1 ? selectFilters.value.push({ column, value }) : (selectFilters.value[index].value = value)
    }
}

const createNewUser = () => {
    router.push('/management/userandprofile/newuser/')
    sessionStore.setRoute('/management/userandprofile/newuser/')
}
</script>

<template>
    <v-row justify="end" v-show="!loading" class="ma-0">
        <InputsBtnPrimary :icon="'gridicons:add-outline'" :event="createNewUser">Crear usuario</InputsBtnPrimary>
    </v-row>
    <DataTable
        :items="items"
        :headers="headers"
        :loading="loading"
        :filterFn="filterUsers"
        :selectFilters="selectFilters"
        :hiddenColumns="['short_name', 'rut']"
        searchLabel="Ingresa el nombre"
    >
        <template #filters>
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
            <v-row v-show="!loading" class="mt-4 mb-2">
                <v-col class="py-0 px-4" sm="12">
                    <AdvancedFiltersToggle v-model="showAdvancedFilters" />
                </v-col>
            </v-row>
        </template>

        <template #item.full_name="{ item }">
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
        <template #item.profiles="{ item }">
            <template v-for="(profile, index) of item.columns.profiles" :key="index">
                <TextsChipSection class="ma-1">
                    <div style="font-size: 12px">
                        {{ profile.oae + ' - ' + profile.profile }}
                    </div>
                </TextsChipSection>
            </template>
        </template>
        <template #item.actions="{ item }">
            <UserActionsTable :reloadTable="getData" :item="item.columns" />
        </template>
    </DataTable>
</template>

<style lang="scss">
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

.select .v-label {
    font-weight: 400 !important;
}
</style>
