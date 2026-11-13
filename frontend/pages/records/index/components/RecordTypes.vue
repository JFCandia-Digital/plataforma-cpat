<script setup>
import { useSessionStore } from '~/stores/session.store'
import { getInstructionsByIdService } from '~/services/contents/getInstructionsById.service'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'

const newRecordOptions = ref([
    {
        id: 1,
        value: 'PA',
        short_label: 'PA no trámite',
        label: '',
        description: '',
    },
    {
        id: 2,
        value: 'PT',
        short_label: 'PA trámite',
        label: '',
        description: '',
    },
    {
        id: 3,
        value: 'TR',
        short_label: 'Trámite',
        label: '',
        description: '',
    },
])

const sessionStore = useSessionStore()

onMounted(() => {
    getData()
})

const [loadingGetInfo, callToFetchGetInfo] = useFetchAndLoad()
const getData = () => {
    const fetch = async () => await callToFetchGetInfo(getInstructionsByIdService(16))
    const success = (res) => {
        if (res?.items?.[0]?.content) {
            const data = JSON.parse(String(res.items[0].content).replaceAll('\n', ''))
            newRecordOptions.value = data
        }
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido obtener las instituciones:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <v-row class="h-auto h-auto">
        <v-col
            v-show="!loadingGetInfo"
            v-for="items of newRecordOptions"
            :style="'min-height: 100%'"
            class="text-text"
            sm="12"
            md="4"
            :key="items.id"
        >
            <v-card
                :variant="sessionStore.theme == 'darkTheme' ? 'outlined' : 'elevated'"
                class="pa-3 h-100 d-flex bg-bgSecondary align-center"
                elevation="0"
                :style="'min-height: ' + (sessionStore.size * 12 + 190) + 'px;'"
            >
                <div class="flex items-center justify-center w-100">
                    <v-card-title
                        :style="'text-align: center; font-size: ' + (sessionStore.size + 18) + 'px'"
                        class="text-center text-text card-header-PA"
                    >
                        {{ items.nombre }}
                    </v-card-title>
                    <v-divider :thickness="4" color="c_primary" class="w-33 border-opacity-100"></v-divider>
                    <v-card-text
                        :style="'font-size: ' + (sessionStore.size + 14) + 'px'"
                        class="text-text text-left card-body-PA"
                    >
                        {{ items.descripcion }}
                    </v-card-text>
                </div>
            </v-card>
        </v-col>
    </v-row>
</template>

<style lang="scss" scoped>
.card-header-PA {
    min-height: 50px;
    hyphens: initial;
    white-space: pre-line;
}

.card-body-PA {
    min-height: 130px;
}
</style>
