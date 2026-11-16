<script setup>
import { safeRichText } from '~/helpers/richText'
import { usePolicie, blockedByMissingTeam } from '~/composables/usePolicie'
import PeriodsTable from '~/components/management/PeriodsTable.vue'
import PeriodsActionsTable from './components/PeriodsActionsTable.vue'
import { useSessionStore } from '~/stores/session.store'
import { useRouter } from '#imports'

/** stores */
const sessionStore = useSessionStore()
const router = useRouter()

/** services */
import { getContent } from '~~/services/content/content.service'

/** variables reactivas */
const content = ref(0)

onBeforeMount(async () => {
    if (!usePolicie('view_periods') || blockedByMissingTeam(sessionStore.period)) router.push('/auth/access-denied')

    /** load content {id} 14*/
    content.value = await getContent(4)
})

const createNewPeriod = () => {
    router.push('/management/periods/newperiod')
    sessionStore.setRoute('/management/periods/newperiod')
}
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Periodos de actualización']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row class="ma-0" justify="space-between">
                    <v-col cols="auto" class="pa-0">
                        <TextsTitleSection>{{ content.title }}</TextsTitleSection>
                    </v-col>
                    <v-col cols="auto" class="pa-0">
                        <InputsBtnPrimary :icon="'gridicons:add-outline'" :event="createNewPeriod">
                            Agregar periodo
                        </InputsBtnPrimary>
                    </v-col>
                </v-row>
                <v-row class="ma-0" justify="space-between">
                    <v-col sm="12" class="pa-0">
                        <TextsTextSection class="my-2">
                            <span v-html="safeRichText(content.content)"></span>
                        </TextsTextSection>

                        <TextsSubtitleSection class="my-5">Buscar Periodos de actualización</TextsSubtitleSection>
                        <periods-table :actionsComponent="PeriodsActionsTable" />
                    </v-col>
                </v-row>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>
