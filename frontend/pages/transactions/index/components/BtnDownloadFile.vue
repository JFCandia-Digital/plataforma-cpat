<script setup>
import { getUrlDownloadFileService } from '~~/services/transactions'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { Icon } from '@iconify/vue'
import { useSessionStore } from '~/stores/session.store'
import { useAsync } from '~/composables/useAsync'
const sessionStore = useSessionStore()

const errorMessage = ref(null)

const [loading, callToFetch] = useFetchAndLoad()

const onDownloadFile = () => {
    const fetch = async () => await callToFetch(getUrlDownloadFileService())
    const success = (res) => {
     
        // const data = getProcessesDetailAdapter(res)
         if (res.message) {
            errorMessage.value = res.message[0]
         } else {
              window.open(res, '_blank')
          }
    }
    const failed = (err) => {
        throw 'Error al obtener la url del archivo de descarga:: ' + err
    }

    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <div class="box-download">
        <div class="inline-flex gap-5">
            <div style="width: auto">
                <TextsTextSection style="font-weight: 700; color: #373737"
                    >Planilla base transacciones</TextsTextSection
                >
                <TextsTextSection style="font-size: 12"
                    >Para cada mes debe completar los datos de transacciones según corresponda.</TextsTextSection
                >
            </div>
        </div>
        <InputsBtnPrimary v-if="sessionStore.profile.profile.policies.includes('download_transactions')" :event="onDownloadFile">Descargar planilla</InputsBtnPrimary>
    </div>
    <div style="color: #e22c2c ;position: relative;top:-18px" :v-show="errorMessage">{{ errorMessage }}</div>
</template>

<style lang="scss">
@use './settings';

.box-download {
    display: inline-flex;
    justify-content: space-between;
    justify-items: center;
    gap: 5px;
    padding: 10px 15px;
    width: 100%;
    height: 66px;
    border: 1px solid #ccc;
    border-radius: 10px;
    background-color: var(--bgSecondary);
    margin-top: 34px;
    margin-bottom: 34px;
}
</style>
