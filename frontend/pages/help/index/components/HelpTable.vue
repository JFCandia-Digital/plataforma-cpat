<template>
    <v-container fluid class="pa-0" v-if="!loadingCreateUser">
        <v-list>
            <v-list-item
                v-for="(item, index) in data"
                :key="index"
                :title="`${item.name}`"
                style="height: 60px; margin: 12px 0px; border-bottom: 1px solid #ccc"
                :subtitle="`${item.size_mb}MB`"
            >
                <template v-slot:append>
                    <v-btn @click="() => downloadFile(item.id)" block rounded="xl" class="btn-download">Descargar</v-btn>
                </template>
            </v-list-item>
        </v-list>
    </v-container>

    <div class="mt-5 mx-0 px-0" v-if="loadingCreateUser">
        <v-skeleton-loader type="article"></v-skeleton-loader>
    </div>
</template>

<script setup>
import { ref } from 'vue'
import { useAsync } from '~/composables/useAsync'
import { getManualesService } from '~/services/help/getManuales.service'
import { getResourceDownloadService } from '~/services/contents/getResourceDownload.service'

const data = ref(null)

const [loadingCreateUser, callToFetchCreateUser] = useFetchAndLoad()
const [loading, callToFetch] = useFetchAndLoad()
onMounted(() => {
    getData()
})

const downloadFile = (id) => {
    const fetch = async () => await callToFetch(getResourceDownloadService(id))
    const success = (res) => {
        if (res.url) {
            window.open(res.url, '_blank')
        }
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido crear el recurso:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const getData = () => {
    const fetch = async () => await callToFetchCreateUser(getManualesService())
    const success = (res) => {
        data.value = res.items
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido crear el recurso:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<style lang="scss">
.v-list-item-title {
    font-weight: bold;
}
.btn-download {
    text-transform: none;
    background: var(--softPrimary);
    color: #2196f3;
    height: 30px;
    font-size: 14px;
    line-height: 18px;
    letter-spacing: 0;
    padding: 0px 16px;
}
</style>
