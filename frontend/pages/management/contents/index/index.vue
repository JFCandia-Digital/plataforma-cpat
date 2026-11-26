<script setup>
import { safeRichText } from '~/helpers/richText'
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'
import InstructionTable from './components/InstructionTable'
import NotificationsTable from './components/NotificationsTable'
import ResourcesTable from './components/ResourcesTable.vue'
import DiagnosisTable from './components/DiagnosisTable.vue'
import HelpList from '../../help/HelpList.vue'

import { useSessionStore } from '~/stores/session.store'
import { useRouter } from '#imports'

/** services */
import { getContent } from '~~/services/content/content.service'

const router = useRouter()
const sessionStore = useSessionStore()

/** variables reactivas */
const content = ref(0)
const tab = ref(sessionStore.content)

onBeforeMount(async () => {
    if (!usePolicie('view_management') || blockedByMissingTeam(sessionStore.period)) router.push('/auth/access-denied')

    /** load content {id} 14*/
    content.value = await getContent(6)
})
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Contenidos', 'Ayuda']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row class="ma-0">
                    <v-col class="pa-0">
                        <TextsTitleSection>{{ content.title }}</TextsTitleSection>
                        <TextsTextSection class="mt-5">
                            <span v-html="safeRichText(content.content)"></span>
                            <v-card class="mt-5 bg-main" elevation="0">
                                <v-tabs
                                    style="margin-bottom: 20px"
                                    class="tabs"
                                    v-model="tab"
                                    color="var(--primary)"
                                    align-tabs="center"
                                >
                                    <v-tab class="tab_content" value="one">Enunciados e instrucciones</v-tab>
                                    <v-tab class="tab_content" value="two">Notificaciones automáticas</v-tab>
                                    <v-tab class="tab_content" value="three">Recursos informativos</v-tab>
                                    <v-tab class="tab_content" value="five">Diagnóstico</v-tab>
                                    <v-tab class="tab_content" value="four">Ayuda</v-tab>
                                </v-tabs>
                                <v-window v-model="tab">
                                    <v-window-item class="pt-4" value="one">
                                        <InstructionTable />
                                    </v-window-item>

                                    <v-window-item class="pt-4" value="two">
                                        <NotificationsTable />
                                    </v-window-item>

                                    <v-window-item class="pt-4" value="three">
                                        <ResourcesTable />
                                    </v-window-item>
                                    <v-window-item class="pt-4" value="five">
                                        <DiagnosisTable />
                                    </v-window-item>
                                    <v-window-item class="pt-4" value="four">
                                        <HelpList />
                                    </v-window-item>
                                </v-window>
                            </v-card>
                        </TextsTextSection>
                    </v-col>
                </v-row>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>

<style lang="scss">
.tabs {
    border-bottom: 1px solid #bbb;
    box-sizing: border-box;
    .v-slide-group__content {
        flex: 0 0;
    }
}

.v-tab__slider {
    min-height: 4px !important;
    z-index: 1000;
}

.tab_content {
    width: 300px;
    text-transform: inherit;
    text-decoration: underline;
    font-size: 16px;
    font-weight: 400;
}

.v-slide-group-item--active {
    text-decoration: none;
}
</style>
