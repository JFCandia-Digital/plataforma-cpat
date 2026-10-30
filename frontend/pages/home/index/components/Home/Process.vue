<template>
    <CardsSection>
        <TransitionsSlideX>
            <v-row class="align-center">
                <v-col md="12">
                    <div class="d-flex align-center">
                        <v-icon class="icon--calendar" icon="mdi mdi-calendar-month-outline" size="large"></v-icon>
                        <TextsSubtitleSection class="card--period__title ml-2">{{ content.title }} </TextsSubtitleSection>
                    </div>
                </v-col>
                <v-col md="12">
                    <div class="mt-5" v-html="safeRichText(content.content)"></div>
                </v-col>
            </v-row>
            <!-- <v-row v-for="i in 3" :key="i">
                <v-col>
                    <v-chip class="mb-5"> 24/03 al 16/04 </v-chip>

                    <h3>Permite cierre de Autoridad institucional</h3>

                    <p>La sección de transacciones no estará habilitada en este período</p>
                </v-col>
            </v-row> -->
        </TransitionsSlideX>
    </CardsSection>
</template>


<script setup>
import { safeRichText } from '~/helpers/richText'
/** services */
import { getContent } from '~~/services/content/content.service'
import { useSessionStore } from '~/stores/session.store'

const sessionStore = useSessionStore()

/** variables reactivas */
const content = ref(0)

onBeforeMount(async () => {
    //if (!usePolicie('view_resources') || blockedByMissingTeam(sessionStore.period)) router.push('/auth/access-denied')

    /** load content {id} 14*/
    content.value = await getContent(21)
    // console.log(content)
})
</script>

<style>
.card--period__title {
    color: #000000 !important;
}

.icon--calendar {
    background-color: #f2f2f2;
    border-radius: 4px;
    padding: 24px;
    font-size: 24px !important;
    color: #0f69c4;
}

@media (min-width: 1920px) {
    .icon--calendar::before {
        font-size: 30px;
    }
}
</style>
