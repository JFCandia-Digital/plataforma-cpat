<script setup>
import { safeRichText } from '~/helpers/richText'
import { usePolicie, blockedByMissingTeam } from '~/composables/usePolicie'
import { useSessionStore } from '~/stores/session.store'
import { useRouter } from '#imports'

/** services */
import { getContent } from '~~/services/content/content.service'

/** components */
import NotificationTable from './components/NotificationTable.vue'

/* stores */
const sessionStore = useSessionStore()
const router = useRouter()

/** variables reactivas */
const content = ref(0)

onBeforeMount(async () => {
    if (!usePolicie('view_management') || blockedByMissingTeam(sessionStore.period)) router.push('/auth/access-denied')

    /** load content {id} 14*/
    content.value = await getContent(7)
})

onBeforeMount(() => {
    if (!usePolicie('view_home')) router.push('/home')
})

const createNotification = () => {
    router.push('/management/notifications/newnotification')
    sessionStore.setRoute('/management/notifications/newnotification')
}
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Notificaciones']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row class="ma-0" justify="space-between">
                    <v-col cols="auto" class="pa-0">
                        <TextsTitleSection>{{ content.title }} </TextsTitleSection>
                    </v-col>
                    <v-col cols="auto" class="pa-0">
                        <InputsBtnPrimary :icon="'gridicons:add-outline'" :event="createNotification">
                            Agregar notificación
                        </InputsBtnPrimary>
                    </v-col>
                </v-row>
                <v-row class="ma-0" justify="space-between">
                    <v-col sm="12" class="pa-0">
                        <TextsTextSection class="my-2">
                            <span v-html="safeRichText(content.content)"></span>
                        </TextsTextSection>
                        <TextsSubtitleSection class="my-5">Buscar notificaciones</TextsSubtitleSection>
                        <notification-table />
                    </v-col>
                </v-row>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>
