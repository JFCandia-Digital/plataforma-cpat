<script setup>
import { safeRichText } from '~/helpers/richText'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'

import { updateCtdService } from '~/services/ctd/updateCtd.service'
import { getCtdStatusService } from '~/services/ctd/getCtdStatus.service'

import { updateEtapasService } from '~/services/ctd/updateCtd.service'
import { getEtapasStatusService } from '~/services/ctd/getCtdStatus.service'

import { useAlertsStore } from '~/stores/alerts.store'
import { useSessionStore } from '~/stores/session.store'
import { onMounted } from 'vue'
import { useRouter } from '#imports'
const router = useRouter()
const sessionStore = useSessionStore()
const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
const { data, pending, error, refresh } = await useFetch(API_BASE + '/contenidos/ayuda/' + 23, {
    headers: {
        'Content-Type': 'application/json',
        Authorization: 'Bearer ' + token,
        oae: `${sessionStore.profile.oae_id}`,
        rut: `${sessionStore.user.rut}`,
        perfil: `${sessionStore.profile?.profile?.profile_id}`,
    },
})

const alertsStore = useAlertsStore()
const task_id = ref(null)
const isdisabled = ref(false)
const processingUpload = ref(null)
const processingEtapaUpload = ref(null)

onBeforeMount(() => {
    if (!usePolicie('view_management') || blockedByMissingTeam(sessionStore.period)) router.push('/auth/access-denied')
})

const [loadingDownloadRnt, callToFetchDownloadRnt] = useFetchAndLoad()
const loadNotificadorEtapas = () => {
    isdisabled.value = true
    const fetch = async () =>
        await callToFetchDownloadRnt(
            updateEtapasService(sessionStore.profile.oae_id, sessionStore.user.rut, sessionStore.profile?.profile?.profile_id)
        )
    const success = (data) => {
        task_id.value = data.tarea_id
        getStatusEtapas()
    }
    const failed = (err) => {
        isdisabled.value = false
        alertsStore.setAlert({
            type: 'failed',
            text: 'Ha habido un error al sincronizar etapas',
        })
        throw 'ERROR: No se han podido actualizar los registros de etapas:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const getStatusEtapas = () => {
    const fetch = async () =>
        await callToFetchDownloadRnt(
            getEtapasStatusService(
                sessionStore.profile.oae_id,
                sessionStore.user.rut,
                sessionStore.profile?.profile?.profile_id,
                task_id.value
            )
        )
    const success = (data) => {
        if (data.estado == 'Finalizado') {
            isdisabled.value = false
            processingEtapaUpload.value = 100
            alertsStore.setAlert({
                type: 'success',
                text: 'Actualizando registros',
            })
        } else {
            processingEtapaUpload.value = data.avance
            setTimeout(() => {
                getStatusEtapas()
            }, 2000)
        }
    }
    const failed = (err) => {
        isdisabled.value = false
        alertsStore.setAlert({
            type: 'failed',
            text: 'Ha habido un error al actualizar las etapas',
        })
        throw 'ERROR: No se han podido actualizar los registros de etapas:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Etapas de notificaciones']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row class="ma-0" justify="space-between">
                    <v-col class="pa-0">
                        <TextsTitleSection v-show="data">{{ data.items[0].title }} </TextsTitleSection>
                        <TextsTextSection v-show="data" class="my-5">
                            <span v-html="safeRichText(data.items[0].content)"></span>
                        </TextsTextSection>
                        <InputsBtnPrimary
                            :disabled="isdisabled"
                            :icon="'material-symbols:download-sharp'"
                            :event="loadNotificadorEtapas"
                        >
                            Sincronizar etapas notificación
                        </InputsBtnPrimary>
                    </v-col>
                </v-row>
                <div v-show="processingEtapaUpload !== null" class="flex flex-column" style="padding: 20px 00px">
                    <div
                        :style="{
                            width: `${processingEtapaUpload}%`,
                            transition: 'width .6s ease-in-out',
                            height: '3px',
                            backgroundColor: '#0F69c4',
                        }"
                    ></div>
                    <TextsTextSection v-if="processingEtapaUpload !== 100" style="font-size: 12px"
                        >Ejecutando {{ processingEtapaUpload?.toFixed(2) }}%
                    </TextsTextSection>
                    <TextsTextSection v-else style="font-size: 12px"
                        >Proceso finalizado {{ processingEtapaUpload?.toFixed(2) }}%
                    </TextsTextSection>
                </div>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>
<style lang="scss">
.tabs {
    .v-slide-group__content {
        flex: 0 0;
    }
}
</style>
