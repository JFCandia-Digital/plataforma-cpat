<script setup>
import { useRouter } from '#imports'
import { safeRichText } from '~/helpers/richText'
import { useSessionStore } from '~/stores/session.store'
import { getContent } from '~~/services/content/content.service'
import ScheduledTable from './components/ScheduledTasksTable'

/** variables reactivas */
const content = ref(0)
const sessionStore = useSessionStore()
const router = useRouter()

onBeforeMount(async () => {
    if (!usePolicie('view_management') || blockedByMissingTeam(sessionStore.period)) router.push('/auth/access-denied')
    content.value = await getContent(22)
})
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Tareas Programadas']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row class="ma-0">
                    <v-col sm="12" class="pa-0">
                        <TextsTitleSection>{{ content?.title }}</TextsTitleSection>
                        <TextsTextSection class="mt-5">
                            <span v-html="safeRichText(content?.content)"></span>
                        </TextsTextSection>
                        <TextsSubtitleSection class="my-5">Buscar Tareas Programadas</TextsSubtitleSection>
                        <ScheduledTable></ScheduledTable>
                    </v-col>
                </v-row>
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
