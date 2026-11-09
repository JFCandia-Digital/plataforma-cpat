<script setup>
import { safeRichText } from '~/helpers/richText'
/** composables */
const [loading, callToFetch] = useFetchAndLoad()

/** components */
import DocumentResource from './components/DocumentResource.vue'
import VideoResource from './components/VideoResource.vue'
import LinksResource from './components/LinksResource.vue'

/** services */
import { getContent } from '~~/services/content/content.service'
import { getResourcesService } from '~/services/resources/resources.service'

/** stores */
import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()

/** variables reactivas */
const content = ref(0)
const videos = ref([])
const enlaces = ref([])
const documents = ref([])
const tab = ref('documentos')

onBeforeMount(async () => {
    if (!usePolicie('view_resources') || blockedByMissingTeam(sessionStore.period)) router.push('/auth/access-denied')

    /** load content {id} 14*/
    content.value = await getContent(14)
})

onMounted(() => {
    getResources()
})

const categorizeResources = (resources) => {
    const resourceCategory = resources.items.reduce(
        (acc, resource) => {
            switch (resource.doc_type) {
                case 1:
                    acc.documents.push(resource)
                    break
                case 2:
                    acc.videos.push(resource)
                    break
                default:
                    acc.links.push(resource)
                    break
            }
            return acc
        },
        { videos: [], links: [], documents: [] }
    )

    videos.value = resourceCategory.videos
    enlaces.value = resourceCategory.links
    documents.value = resourceCategory.documents
}

const getResources = () => {
    const fetch = async () => await callToFetch(getResourcesService())
    const success = (data) => {
        categorizeResources(data)
    }
    const failed = (err) => {
        // console.log(err)
    }
    useAsync(fetch, success, failed, () => {})
}
</script>
<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Recursos informativos']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row class="ma-0" justify="space-between">
                    <v-col cols="auto" class="pa-0">
                        <TextsTitleSection>{{ content.title }} </TextsTitleSection>
                    </v-col>
                </v-row>
                <v-row class="ma-0" justify="space-between">
                    <v-col sm="12" class="pa-0">
                        <TextsTextSection class="my-2">
                            <!-- {{ content.content }} -->
                            <div v-html="safeRichText(content.content)"></div>
                        </TextsTextSection>
                    </v-col>
                </v-row>
                <v-row>
                    <v-col sm="12">
                        <!-- tabs -->
                        <TextsSubtitleSection>Tipos de recursos </TextsSubtitleSection>
                        <v-card class="mt-5 bg-main" elevation="0">
                            <v-tabs style="margin-bottom: 20px" class="tabs" v-model="tab" color="var(--primary)">
                                <v-tab class="tab_content" value="documentos">Documentos</v-tab>
                                <v-tab class="tab_content" value="videos">Videos</v-tab>
                                <v-tab class="tab_content" value="enlaces">Enlaces</v-tab>
                            </v-tabs>
                            <v-window v-model="tab">
                                <v-window-item class="" value="documentos">
                                    <DocumentResource :resource="documents" />
                                </v-window-item>
                                <v-window-item class="" value="videos">
                                    <VideoResource :resource="videos" />
                                </v-window-item>
                                <v-window-item class="" value="enlaces">
                                    <LinksResource :resource="enlaces" />
                                </v-window-item>
                            </v-window>
                        </v-card>
                    </v-col>
                </v-row>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>

<style lang="scss">
.v-tabs {
    .v-btn__content {
        font-weight: 400;
        text-transform: capitalize;
    }
}
</style>
