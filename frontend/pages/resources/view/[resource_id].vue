<script setup>
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'
import { getResourcesByIdService } from '~/services/contents/getResourcesById.service'
import { getResourceDownloadService } from '~/services/contents/getResourceDownload.service'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useSessionStore } from '~/stores/session.store'
import { useAsync } from '~/composables/useAsync'

import { useAlertsStore } from '~/stores/alerts.store'
import { safeRichText } from '~/helpers/richText'

const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()

const route = useRoute()
const router = useRouter()
const resource_id = ref(route.params?.resource_id)

const formData = ref({})
const profile_id = ref(null)
const downloadlink = ref(null)
const oae_id = ref(null)
const filename = ref(null)
const type = ref(null)
const oaes_list = ref([])
const isEditUser = ref(false)

const newProfile = ref(null)

onBeforeMount(() => {
    setTimeout(() => {
        getData()
       
       
    }, 500)
})



const openDownload = () => {
    window.open(downloadlink.value, '_blank')
}

const [loadingGetUser, callToFetchGetUser] = useFetchAndLoad()
const getData= () => {
    const fetch = async () => await callToFetchGetUser(getResourcesByIdService(resource_id.value))
    const success = (res) => {
        
        formData.value = res.items[0]
        filename.value = res.items[0].doc_title
        profile_id.value = res.profile_id
        oae_id.value = res.oae_id
        type.value = res.items[0].document_type
        downloadFile(resource_id.value, filename.value.split('.')[0])
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener el usuario por rut:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const discard = () => {
  
    router.push('/resources')
    sessionStore.setRoute('/resources')
}

onBeforeMount(() => {
    if (!usePolicie('view_resources')|| blockedByMissingTeam(sessionStore.period)) router.push('/auth/access-denied')
})

const downloadFile = (id , name) => {
    
    const fetch = async () => await callToFetchGetUser(getResourceDownloadService(id, name,type.value))
    const success = (res) => {
        if (res.url) {
            downloadlink.value = res.url
        }
        // window.open(res, '_blank')
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener el URL:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Recursos informativos', 'Ver']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row justify="space-between">
                    <v-col sm="12">
                        <v-form>
                            <TextsTitleSection>{{formData.title}}</TextsTitleSection>
                           
                        </v-form>
                        <v-row v-if="Object.keys(formData).length">
                            <v-col style="margin-top:16px">

                                <div v-html="safeRichText(formData.doc_description)">
                                  
                                </div>
     
    
                               
                               
                            </v-col>
                        </v-row>
                        <v-row v-if="!Object.keys(formData).length">
                            <v-col>
                                <v-skeleton-loader class="mt-5" type="article"></v-skeleton-loader>
                            </v-col>
                        </v-row>
                    </v-col>
                    <v-row justify="end">
                                    <v-col cols="auto" style="display: flex; gap: 8px; margin: 24px 0px 0px 0px">
                                        <InputsBtnSecondary :event="discard" style="min-width: 100px;"> Atrás </InputsBtnSecondary>
                                        <InputsBtnPrimary v-if="usePolicie('download_resources')" :event="openDownload" style="min-width: 100px;"> Descargar </InputsBtnPrimary>
                                      <InputsBtnPrimaryDisabled v-if="!usePolicie('download_resources')" style="min-width: 100px;">Descargar</InputsBtnPrimaryDisabled>
                                    </v-col>
                                </v-row>
                </v-row>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>
