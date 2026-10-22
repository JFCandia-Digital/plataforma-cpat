<script setup>
import { safeRichText } from '~/helpers/richText'
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { createBackupService } from '~/services/backups/createBackup.service'
import { useSessionStore } from '~/stores/session.store'
import { useAlertsStore } from '~/stores/alerts.store'
import { useRouter } from '#imports'
const router = useRouter()

const sessionStore = useSessionStore()
const env = useRuntimeConfig()
const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
const { data, pending, error, refresh } = await useFetch( env.public.API_CONTENIDOS + '/contenidos/ayuda/'+9, {
    headers: {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + token,
            'oae':`${sessionStore.profile.oae_id}` ,
            'rut':`${sessionStore.user.rut}`,
            'perfil':`${sessionStore.profile?.profile?.profile_id }` ,
        },
})



const alertsStore = useAlertsStore()
const backup_url = ref(null)

const [loadingBackup, callToFetchBackup] = useFetchAndLoad()
const createBackup = () => {
    const fetch = async () => await callToFetchBackup(createBackupService(sessionStore.profile.oae_id, sessionStore.user.rut, sessionStore.profile?.profile?.profile_id))
    const success = (data) => {
        backup_url.value = data
        alertsStore.setAlert({
            type: 'success',
            text: 'Se ha generado una versión exitosamente',
        })
    }
    const failed = (err) => {
        alertsStore.setAlert({
            type: 'failed',
            text: 'Ha habido un error al generar la versión',
        })
        throw 'ERROR: No se han podido correr el proceso de backup:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

onBeforeMount(() => {
    if (!usePolicie('view_management')) router.push('/auth/access-denied')
})
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Versión']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row class="ma-0" justify="space-between">
                    <v-col class="pa-0">
                        <TextsTitleSection v-show="data">{{data.items[0].title}} </TextsTitleSection>
                        <TextsTextSection  v-show="data" class="my-5">
                            <span v-html="safeRichText(data.items[0].content)"></span>
                        </TextsTextSection>
                        <InputsBtnPrimary :disabled="loadingBackup" :icon="'clarity:backup-restore-line'" :event="createBackup">
                            Crear punto de recuperación
                        </InputsBtnPrimary>
                    </v-col>
                </v-row>
                <v-row class="ma-0" v-show="backup_url" justify="space-between">
                    <v-col sm="12">
                        <TextsSubtitleSection>Punto de recuperación </TextsSubtitleSection>
                        <TextsTextSection class="my-5">
                            <a :href="backup_url" target="_blank">
                                <InputsBtnPrimary :disabled="false" :loading="false"> Descargar aqui </InputsBtnPrimary>
                            </a>
                        </TextsTextSection>
                    </v-col>
                </v-row>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>
