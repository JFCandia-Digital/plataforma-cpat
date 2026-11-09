<script setup>
import { ref, computed } from 'vue'
import { useSessionStore } from '~/stores/session.store'
import { useRouter } from '#imports'
import { getInstructionsByIdService } from '~/services/contents/getInstructionsById.service'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'

const sessionStore = useSessionStore()
const router = useRouter()

const props = defineProps({
    is_ctd: { type: Boolean, required: true, default: false },
})

const itemsDashboard = ref([])
const cardsCTD = ref([])
const title = ref('')

onBeforeMount(() => {
    if (props.is_ctd) {
        getData()
    }
})

const [loadingGetInfo, callToFetchGetInfo] = useFetchAndLoad()
const getData = () => {
    const fetch = async () => await callToFetchGetInfo(getInstructionsByIdService(17))
    const success = (res) => {
        if (res.items.length) {
            const [item] = res.items
            title.value = item.title
            const data = formatData(item.content)
            const cards = data.map((element) => {
                return {
                    ...MatchById(element.id),
                    title: element.nombre,
                    description: element.descripcion,
                    id: element.id,
                }
            })
            itemsDashboard.value = cards
        }
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener las instituciones:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const formatData = (data) => JSON.parse(data)

const cardsEditor = [
    {
        title: 'Registrar procedimientos administrativos y\ntramitaciones',
        description: 'El equipo de trabajo informa los procedimientos administrativos y otras tramitaciones de la institución',
        path: '/records',
        action: 'Ir a registro',
    },
    {
        title: 'Completar transacciones',
        description: 'Sección disponible a partir de 2024, para informar las transacciones del período',
        path: '/transactions',
        action: 'Ir a transacciones',
    },
]

const templatePath = [
    {
        id: 1,
        path: '/team',
        action: 'Crear equipo de trabajo',
    },
    {
        id: 2,
        path: '/records',
        action: 'Ir a registro',
    },
]

itemsDashboard.value = props.is_ctd ? cardsCTD.value : sessionStore.period?.transacciones ? cardsEditor : [cardsEditor.shift()]

const goToPath = (route) => {
    sessionStore.setRoute(route)
    router.push(route)
}

const MatchById = (id) => templatePath.find((item) => item.id == id)

const sizing = computed(() => 12 / itemsDashboard.value.length)
</script>

<template>
    <CardsSection>
        <TextsTitleSection> {{ title }} </TextsTitleSection>
        <v-row class="h-auto my-1" v-if="itemsDashboard.length > 0">
            <v-col
                v-for="({ title, description, action, path }, index) in itemsDashboard"
                :style="'min-height: 100%'"
                :key="title"
                class="text-text mx-0 px-0"
                sm="12"
                :md="sizing"
            >
                <v-card
                    :class="index !== itemsDashboard.length - 1 ? 'card-info-content' : 'card-info-content no-border'"
                    elevation="0"
                >
                    <v-card-title class="d-flex align-center ma-0 pa-1" style="min-height: 90px">
                        <v-progress-circular model-value="100" size="50" width="4" color="var(--primary)">
                            <TextsSubtitleSection>
                                {{ index + 1 }}
                            </TextsSubtitleSection>
                        </v-progress-circular>
                        <TextsTitleSection class="mx-2 ln-24 multiline">
                            {{ title }}
                        </TextsTitleSection>
                    </v-card-title>
                    <TextsTextSection class="ma-3 description-card" style="min-height: 120px">
                        {{ description }}
                    </TextsTextSection>
                    <v-card-actions v-if="action" class="d-flex justify-end mt-5 mb-2">
                        <InputsBtnPrimary :event="() => goToPath(path)">
                            {{ action }}
                        </InputsBtnPrimary>
                    </v-card-actions>
                </v-card>
            </v-col>
        </v-row>
    </CardsSection>
</template>

<style lang="scss" scoped>
.card-info-content {
    border-right-color: var(--c_secondaty);
    min-height: 200px;
    border-right-width: 1px;
    border-radius: 0px;
    border-bottom-width: 0px;
    padding: 0 10px;
}

.no-border {
    border-right-width: 0;
}

.ln-24 {
    line-height: 20px;
}

.multiline {
    max-width: 70%;
    hyphens: initial;
    white-space: pre-wrap;
}
</style>
