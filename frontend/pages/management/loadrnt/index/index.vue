<script setup>
import { safeRichText } from '~/helpers/richText'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { downloadRntService } from '~/services/integrations/downloadRnt.service'
import { getRntStatusService } from '~/services/integrations/getRntStatus.service'
import { useAlertsStore } from '~/stores/alerts.store'
import { useSessionStore } from '~/stores/session.store'
import { onMounted } from 'vue';
import { useRouter } from '#imports'
const router = useRouter()
const sessionStore = useSessionStore()
const env = useRuntimeConfig()
const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
const { data, pending, error, refresh } = await useFetch( env.public.API_CONTENIDOS + '/contenidos/ayuda/'+8, {
    headers: {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + token,
            'oae':`${sessionStore.profile.oae_id}` ,
            'rut':`${sessionStore.user.rut}`,
            'perfil':`${sessionStore.profile?.profile?.profile_id }` ,
        },
})

const alertsStore = useAlertsStore()
const id_rnt = ref(null)

const processingUpload = ref(null)

onBeforeMount(() => {
    if (!usePolicie('view_management')|| blockedByMissingTeam(sessionStore.period)) router.push('/auth/access-denied')
})

onMounted(() => {
   
    (!!sessionStore.idrnt && sessionStore.idrnt !== '') && getStatus()
})

const [loadingDownloadRnt, callToFetchDownloadRnt] = useFetchAndLoad()
const downloadRnt = () => {
    const fetch = async () => await callToFetchDownloadRnt(downloadRntService(sessionStore.profile.oae_id, sessionStore.user.rut, sessionStore.profile?.profile?.profile_id))
    const success = (data) => {
        
        sessionStore.setIdRnt(data.task_id)
        id_rnt.value = data.task_id
        let loading = true
       
        getStatus()
      /*  while (loading) {
         
            getStatus()
            if (processingUpload.value == 100 || processingUpload.value == null) {
                loading = false
            }
        }*/

        /*alertsStore.setAlert({
            type: 'success',
            text: 'Los registros RNT se han actualizado exitosamente',
        })*/
    }
    const failed = (err) => {
        alertsStore.setAlert({
            type: 'failed',
            text: 'Ha habido un error al actualizar los registros RNT',
        })
        throw 'ERROR: No se han podido actualizar los registros de RNT:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}


const getStatus =  () => {
   
    const fetch = async () =>
        await callToFetchDownloadRnt(getRntStatusService(sessionStore.profile.oae_id, sessionStore.user.rut, sessionStore.profile?.profile?.profile_id, id_rnt.value))
    const success = (data) => {
      
        if (data.estado == 'Finished') {
           
            processingUpload.value = 100
            sessionStore.setIdRnt('')
            alertsStore.setAlert({
            type: 'success',
            text: 'Actualizando registros',
        })
            return
        } else {
         
            processingUpload.value = data.avance
            setTimeout(() =>{
                getStatus()
            }, 2000)
           
        }
    }
    const failed = (err) => {
        alertsStore.setAlert({
            type: 'failed',
            text: 'Error al actualizar',
        })
        processingUpload.value = null

        throw 'ERROR: Error al obtener status RNT:: ' + err
    }
   
      

         if (sessionStore.idrnt !== '') {
            id_rnt.value = sessionStore.idrnt
         }
        useAsync(fetch, success, failed, () => {})
   
}
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Carga RNT']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row class="ma-0" justify="space-between">
                    <v-col class="pa-0">
                        <TextsTitleSection v-show="data">{{data.items[0].title}} </TextsTitleSection>
                        <TextsTextSection v-show="data" class="my-5">
                            <span v-html="safeRichText(data.items[0].content)"></span>
                        </TextsTextSection>
                        <InputsBtnPrimary
                            :disabled="false"
                            :icon="'material-symbols:download-sharp'"
                            :event="downloadRnt"
                        >
                            Cargar RNT
                        </InputsBtnPrimary>
                    </v-col>
                </v-row>
                <div v-show="processingUpload !== null" class="flex flex-column" style="padding: 20px 00px">
                    <div
                        :style="{
                            width: `${processingUpload}%`,
                            transition: 'width .6s ease-in-out',
                            height: '3px',
                            backgroundColor: '#0F69c4',
                        }"
                    ></div>
                    <TextsTextSection v-if="processingUpload !== 100" style="font-size: 12px">Ejecutando {{processingUpload?.toFixed(2)}}% </TextsTextSection>
                    <TextsTextSection v-else style="font-size: 12px">Proceso finalizado {{processingUpload?.toFixed(2)}}% </TextsTextSection>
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
