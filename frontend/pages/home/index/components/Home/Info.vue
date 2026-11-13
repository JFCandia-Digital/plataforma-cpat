<template>
    <v-col cols="12" md="12" class="cpat-info">
        <v-card class="pa-5">
            <v-card-title class="mb-5">
                <h3 class="cpat-info__title">¿Cómo trabajar en el CPAT?</h3>
            </v-card-title>

            <v-card-text>
                <v-row align="stretch">
                    <v-col v-for="({ title, description, action, path }, index) in itemsDashboard" :key="title">
                        <div class="crear-equipo">
                            <span class="circle-label mb-5"> {{ index + 1 }}</span>

                            <h3 class="mb-4 cpat-info__subtitle">{{ title }}</h3>

                            <p class="mb-4 cpat-info__description">
                                {{ description }}
                            </p>
                            <InputsBtnPrimary class="cpat-info__button" :event="() => goToPath(path)">
                                {{ action }}
                            </InputsBtnPrimary>
                        </div>
                    </v-col>
                </v-row>
            </v-card-text>
        </v-card>
    </v-col>
</template>

<script setup>
import { useRouter } from '#imports'
import { useSessionStore } from '~/stores/session.store'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { getInstructionsByIdService } from '~/services/contents/getInstructionsById.service'

const router = useRouter()
const sessionStore = useSessionStore()
const { profile_id } = sessionStore.profile?.profile

const title = ref('')
const itemsDashboard = ref([])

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
    {
        id: 3,
        path: '/records',
        action: 'Ir a Informar',
    },
]

onMounted(() => {
    getData()
})

const [loadingGetInfo, callToFetchGetInfo] = useFetchAndLoad()
const getData = () => {
    const fetch = async () => await callToFetchGetInfo(getInstructionsByIdService(17))
    const success = (res) => {
        if (res.items.length) {
            // console.log(res)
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

            if (profile_id === 3 || profile_id === 4) {
                itemsDashboard.value = cards.filter((i) => i.path !== '/team')
            }
        }
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido obtener las instituciones:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const goToPath = (route) => {
    sessionStore.setRoute(route)
    router.push(route)
}

const formatData = (data) => JSON.parse(data)

const MatchById = (id) => templatePath.find((item) => item.id == id)
</script>

<style>
.circle-label {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-width: 1.5em;
    height: 1.5em;
    border-radius: 50%;
    padding: 0.2em;
    background: rgb(15 105 196);
    color: white;
    font-size: 0.9rem;
    font-weight: 600;
}

.cpat-info__title {
    font-weight: 500;
    font-size: 24px;
    line-height: 150%;
}

.cpat-info__subtitle {
    font-weight: 500;
    font-size: 19px;
    line-height: 150%;
    letter-spacing: 0px;
}

.cpat-info__description {
    font-weight: 400;
    font-size: 16px;
    line-height: 150%;
}

.cpat-info__button,
.cpat-info__button u {
    text-decoration: none !important;
}
</style>
