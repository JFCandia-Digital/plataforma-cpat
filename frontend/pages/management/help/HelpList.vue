<script setup>
import { Icon } from '@iconify/vue'
import { ref, onMounted, watch } from 'vue'
import { useAsync } from '~/composables/useAsync'
import { getAllFAQService, patchOrderListFAQService } from '~/services/help/help.service'
import draggable from 'vuedraggable'

/** components */
import HelpAction from './HelpActions.vue'

const router = useRouter()

const data = ref(null)
const list = ref(null)
const [loadingCreateUser, callToFetchCreateUser] = useFetchAndLoad()

/** Filtros */
const textFilter = ref('')

onMounted(() => {
    getData()
})

watch(
    () => textFilter.value,
    (textFilter) => {
        if (textFilter === '') data.value = list.value
    }
)

const getData = () => {
    const fetch = async () => await callToFetchCreateUser(getAllFAQService())
    const success = (res) => {
        list.value = res.items
        data.value = res.items
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido crear el recurso:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const agregarPreguntar = () => {
    const routingPath = '/management/help/form/add'

    router.push(routingPath)
    sessionStore.setRoute(routingPath)
}

const filter = (value) => {
    const filteredData = data.value.filter((item) => item.question.includes(value))
    data.value = filteredData
}

const onDragEnd = (event) => {
    const newList = data.value.map((item) => {
        return { id: item.id + '' }
    })

    updateListOrder(newList)
}

const updateListOrder = (list) => {
    const body_ = list

    const fetch = async () => await callToFetchCreateUser(patchOrderListFAQService(body_))
    const success = (res) => {
        //router.push('/management/contents')
        //sessionStore.setContent('four')

        alertsStore.setAlert({
            type: 'success',
            text: 'Instrucción editada exitosamente',
        })
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido crear el recurso:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <v-row justify="space-between">
        <v-col cols="auto"> </v-col>
        <v-col cols="auto">
            <InputsBtnPrimary :icon="'gg:add'" :event="agregarPreguntar"> Agregar pregunta </InputsBtnPrimary>
        </v-col>
    </v-row>
    <v-row>
        <v-col class="px-3">
            <v-text-field
                class="table-search-input my-2"
                v-model="textFilter"
                @update:modelValue="filter"
                color="c_primary"
                hide-detail
                base-color="darkText"
                clearable
                rounded="false"
                density="comfortable"
                clear-icon="mdi:mdi-close"
                append-inner-icon="mdi:mdi-magnify"
                label="Busca por pregunta o respuesta"
                variant="outlined"
                :outlined="true"
            ></v-text-field>
        </v-col>
    </v-row>

    <!-- Drag and Drop List -->
    <v-row>
        <v-col class="px-3">
            <draggable v-model="data" @end="onDragEnd">
                <template #item="{ element }">
                    <li :key="element.id" class="item-list-faq d-flex justify-space-between">
                        <div class="item-content d-flex justify-space-between">
                            <Icon class="mr-2" icon="quill:hamburger" :style="{ fontSize: '24px' }" />
                            <p class="m-0">{{ element.question }}</p>
                            <HelpAction :reloadTable="getData" :item="element" />
                        </div>
                    </li>
                </template>
            </draggable>
        </v-col>
    </v-row>
</template>

<style>
.item-list-faq .item-content {
    padding: 1%;
    cursor: pointer;
    width: 100%;
    background-color: white;
    border: 1px solid #c4c4c4;
}
</style>
