<script setup>
import { safeRichText } from '~/helpers/richText'
/** components */
import HelpFAQ from './components/HelpFAQ.vue'

/** services */
import { getContent } from '~~/services/content/content.service'

/** store */
import { useSessionStore } from '~/stores/session.store'

/** variables config */
const sessionStore = useSessionStore()
const router = useRouter()

/** variables reactivas */
const content = ref(0)
const tab = ref(null)

onBeforeMount(async () => {
    if (!usePolicie('view_help') || blockedByMissingTeam(sessionStore.period)) router.push('/auth/access-denied')
    content.value = await getContent(15)
})
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Ayuda']" />
        <TransitionsSlideX>
            <v-row justify="space-between">
                <v-col sm="12" md="7" lg="9">
                    <CardsSection>
                        <TextsTitleSection>{{ content.title }} </TextsTitleSection>
                        <TextsTextSection class="mt-2"> 
                            <!-- {{ content.content }} -->
                            <div v-html="safeRichText(content.content)"></div>
                        </TextsTextSection>
                        <v-card class="mt-5 bg-main" elevation="0">
                            <v-tabs class="tabs" v-model="tab" color="var(--primary)" align-tabs="center">
                                <v-tab class="tab" value="preguntas_frecuentes">Preguntas frecuentes</v-tab>
                            </v-tabs>
                            <v-window v-model="tab">
                                <v-window-item class="" value="preguntas_frecuentes">
                                    <HelpFAQ />
                                </v-window-item>
                            </v-window>
                        </v-card>
                    </CardsSection>
                </v-col>

                <v-col sm="12" md="5" lg="3">
                    <CardsSection class="card-help">
                        <TextsSubtitleSection
                            >¿No encuentras la ayuda
                            <br />
                            que necesitas?
                        </TextsSubtitleSection>
                        <img src="/img/help.svg" alt="Imagen de soporte" class="w-100 img-help" />

                        <a href="https://digital.gob.cl/contactanos/" target="_blank"
                            ><InputsBtnSecondary :loading="false" :disabled="false"
                                >Contactar a mesa de ayuda</InputsBtnSecondary
                            ></a
                        >
                    </CardsSection>
                </v-col>
            </v-row>
        </TransitionsSlideX>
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

.tab {
    width: 250px;
    text-transform: inherit;
    text-decoration: underline;
    font-size: 16px;
    font-weight: 400;
}

.v-slide-group-item--active {
    text-decoration: none;
}

.card-help {
    text-align: center;
    width: 100%;
    margin-left: auto;

    img {
        height: 200px;
    }
}
</style>
