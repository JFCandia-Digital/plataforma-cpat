<script setup>
import { safeRichText } from '~/helpers/richText'
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'
import { useSessionStore } from '~/stores/session.store'
import { useRouter } from '#imports'
import TeamTable from './components/TeamTable'
import { getPeriodsStatusService } from '~/services/periods/getPeriodsStatus.service'
import { getPeriodStateAdapter } from '~/adapters/periods/getPeriodState.adapter'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { getTeamService } from '~/services/team/getTeam.service'
import { getTeamAdapter } from '~/adapters/team/getTeam.adapter'

const sessionStore = useSessionStore()
const router = useRouter()
const tab = ref(null)

const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
const {
    data: datatitle,
    pending,
    error,
    refresh,
} = await useFetch(API_BASE + '/contenidos/ayuda/' + 19, {
    headers: {
        'Content-Type': 'application/json',
        Authorization: 'Bearer ' + token,
        oae: `${sessionStore.profile.oae_id}`,
        rut: `${sessionStore.user.rut}`,
        perfil: `${sessionStore.profile?.profile?.profile_id}`,
    },
})

onMounted(() => {
    getPeriodData()
})

onBeforeMount(() => {
    if (!usePolicie('view_team')) router.push('/auth/access-denied')
})

const [loadingTeamData, callToFetchTeamData] = useFetchAndLoad()
const getTeamCount = () => {
    const fetch = async () => await callToFetchTeamData(getTeamService(sessionStore.profile.oae_id, sessionStore.user.rut))
    const success = (data) => {
        const formatData = getTeamAdapter(data.Items)
        const count = formatData.filter((obj) => obj.perfil_id === 3 || obj.perfil_id === 4 || obj.perfil_id === 8).length
        sessionStore.setPeriodActive({ ...sessionStore.period, teamCount: count })

        sessionStore.setTeamOae({ ...sessionStore.team, teamOae: formatData })
    }
    const failed = (err) => {
        if (err?.response && err.response?.data) {
            Object.keys(err.response.data).map((obj) => {
                alertsStore.setAlert({
                    type: 'failed',
                    text: err.response.data[obj],
                })
            })
        } else {
            alertsStore.setAlert({
                type: 'failed',
                text: 'No se han podido obtener registros de equipos de trabajo',
            })
        }
        throw 'ERROR: No se han podido obtener registros de equipos de trabajo:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const [loadingPeriodData, callToFetchPeriodData] = useFetchAndLoad()
const getPeriodData = () => {
    const fetch = async () =>
        await callToFetchPeriodData(getPeriodsStatusService(sessionStore.profile.oae_id, sessionStore.user.rut))
    const success = (res) => {
        if (getPeriodStateAdapter(res)?.habilitado) {
            sessionStore.setPeriodActive({
                ...sessionStore.period,
                ...getPeriodStateAdapter(res),
            })
        } else {
            sessionStore.setPeriodActive({
                ...sessionStore.period,
                habilitado: false,
                periodo_abierto: false,
            })
        }
        if (![1, 6].includes(Number(sessionStore.profile?.profile?.profile_id))) {
            getTeamCount()
        }
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener datos del periodo:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}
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
