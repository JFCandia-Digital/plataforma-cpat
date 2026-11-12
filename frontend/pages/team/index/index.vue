<script setup>
import { usePeriodStatus } from '~/composables/usePeriodStatus'
import { useHelpContent } from '~/composables/useHelpContent'
import { useAlertsStore } from '~/stores/alerts.store'
import { safeRichText } from '~/helpers/richText'
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'
import { useSessionStore } from '~/stores/session.store'
import { useRouter } from '#imports'
import TeamTable from './components/TeamTable'

const sessionStore = useSessionStore()
const { loadPeriodStatus } = usePeriodStatus({ alertOnTeamError: true })
const router = useRouter()
const tab = ref(null)

const { data: datatitle, pending, error, refresh } = await useHelpContent(19)

onMounted(() => {
    loadPeriodStatus({ withTeam: true })
})

onBeforeMount(() => {
    if (!usePolicie('view_team')) router.push('/auth/access-denied')
})
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Equipo de trabajo']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row justify="space-between">
                    <v-col sm="12">
                        <TextsTitleSection v-show="datatitle">{{ datatitle.items[0]?.title }}</TextsTitleSection>
                        <TextsTextSection class="mt-5" v-show="datatitle">
                            <div v-html="safeRichText(datatitle.items[0]?.content)"></div>
                            <!-- {{datatitle.items[0]?.content}} -->
                            <TextsSubtitleSection class="my-5">Buscar usuarios</TextsSubtitleSection>
                            <TeamTable></TeamTable>
                        </TextsTextSection>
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
