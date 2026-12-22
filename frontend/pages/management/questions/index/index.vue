<script setup>
import { safeRichText } from '~/helpers/richText'
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'

import { useRouter } from '#imports'
import QuestionsTable from './components/QuestionsTable'

import { useSessionStore } from '~/stores/session.store'

/** services */
import { getContent } from '~~/services/content/content.service'

/** variables reactivas */
const content = ref(0)

const sessionStore = useSessionStore()
const router = useRouter()

onBeforeMount(async () => {
    // Solo administrador (perfil 1)
    if (readSessionProfileId() !== 1 || !usePolicie('view_management') || blockedByMissingTeam(sessionStore.period)) {
        router.push('/auth/access-denied')
        return
    }

    /** load content {id} 14*/
    content.value = await getContent(2)
})
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Preguntas']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row class="ma-0">
                    <v-col sm="12" class="pa-0">
                        <TextsTitleSection>{{ content.title }}</TextsTitleSection>
                        <TextsTextSection class="mt-5">
                            <span v-html="safeRichText(content.content)"></span>
                        </TextsTextSection>
                        <TextsSubtitleSection class="my-5">Buscar preguntas</TextsSubtitleSection>
                        <QuestionsTable></QuestionsTable>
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
