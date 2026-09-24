<script setup>
import ProcessesTableDetail from './components/ProcessesTableDetail.vue'
import { useRouter } from '~/.nuxt/vue-router'
const router = useRouter()
const route = useRoute()
const processId = ref(route.params?.process_id)

const periodName = ref(null)

onBeforeMount(() => {
    if (!usePolicie('view_management')) router.push('/auth/access-denied')
})

const setPeriodName = (name) => {
    periodName.value = name
}
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Procesos de actualización', 'Editar periodo']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row justify="space-between">
                    <v-col sm="12">
                        <TextsTitleSection
                            >Estas viendo:
                            <TextsChipSection :style="'position: relative; top: -3px !important;'">{{
                                periodName
                            }}</TextsChipSection>
                        </TextsTitleSection>
                        <TextsSubtitleSection class="my-5">Buscar institución</TextsSubtitleSection>
                        <processes-table-detail :processId="processId" :setPeriodName="setPeriodName" />
                    </v-col>
                </v-row>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>
