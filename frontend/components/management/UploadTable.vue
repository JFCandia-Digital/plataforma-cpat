<script setup>
import DataTable from '~/components/management/DataTable.vue'
import moment from '~/utils/customMoment'
import { getUploadsService } from '~/services/upload/getUploads.service'
import { useRouter } from '#imports'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'

const props = defineProps({
    // Valor de `modulo` de las cargas a mostrar ("usuarios", "caracterizacion")
    modulo: { type: String, required: true },
    // Clave de contenido de ayuda que se marca en la sesión
    contentKey: { type: String, required: true },
    // Ruta para crear una carga nueva
    newPath: { type: String, required: true },
    buttonLabel: { type: String, required: true },
})

const sessionStore = useSessionStore()
const router = useRouter()
const [loading, callToFetch] = useFetchAndLoad()
const items = ref([])

const headers = [
    { title: 'Archivo', align: 'start', sortable: true, key: 'archivo' },
    { title: 'Usuario', sortable: true, key: 'usuario' },
    { title: 'Fecha', sortable: true, key: 'fecha' },
]

onMounted(() => {
    getData()
    sessionStore.setContent(props.contentKey)
})

const getData = () => {
    const fetch = async () => await callToFetch(getUploadsService())
    const success = (data) => {
        items.value = data.filter((item) => item.modulo == props.modulo)
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido obtener registros:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const createUpload = () => {
    router.push(props.newPath)
}
</script>

<template>
    <v-col cols="auto" class="px-0 py-0" style="display: flex; justify-content: flex-end; margin-bottom: 16px">
        <InputsBtnPrimary :icon="'gridicons:add-outline'" :event="createUpload"> {{ buttonLabel }} </InputsBtnPrimary>
    </v-col>
    <DataTable
        :items="items"
        :headers="headers"
        :loading="loading"
        :pageSizes="[5, 10, 15, 25, 50]"
        :initialItemsPerPage="5"
        searchLabel="Busca por título , fecha , data o ID"
    >
        <template #item.fecha="{ item }">
            {{ moment(new Date(item.columns.fecha), 'DD-MM-YYYY').format('DD-MM-YYYY') || '--' }}
        </template>
    </DataTable>
</template>
