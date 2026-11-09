<script setup>
import { useSessionStore } from '~/stores/session.store'
import Fachada from './components/Fachada.vue'
import Info from './components/Home/Info.vue'
import Estadisticas from './components/Statistics/StatisticsHome.vue'
import Information from './components/InformationHome.vue'

import ResumeHome from './components/Statistics/ResumeHome.vue'
import PeriodStateAdmin from './components/PeriodStateAdmin.vue'
import DialogHome from './components/DialogHome.vue'
import { getPeriodsStatusService } from '~/services/periods/getPeriodsStatus.service'
import { getPeriodStateAdapter } from '~/adapters/periods/getPeriodState.adapter'
import { getTeamService } from '~/services/team/getTeam.service'
import { getTeamAdapter } from '~/adapters/team/getTeam.adapter'

/** new components */
import Resources from './components/Home/Resources.vue'
import Faq from './components/Home/Faq.vue'
import Process from './components/Home/Process.vue'

const sessionStore = useSessionStore()

const { profile_id, is_first_login } = sessionStore.profile?.profile

const isNewCTD = ref(profile_id == 2 && sessionStore?.period?.teamCount < 1)
const showInfoSection = ref(profile_id == 2 || profile_id == 4)

onMounted(() => {
    getPeriodData()
    sessionStore.setRoute('/home')
    sessionStore.setRefresh()
    window.sessionStorage.removeItem('oae_filter_record')
    window.sessionStorage.removeItem('oae_filter_record_name')
})

const [loadingPeriodData, callToFetchPeriodData] = useFetchAndLoad()
const getPeriodData = () => {
    const fetch = async () =>
        await callToFetchPeriodData(getPeriodsStatusService(sessionStore.profile.oae_id, sessionStore.user.rut))
    const success = (res) => {
        sessionStore.setPeriodActive({
            ...sessionStore.period,
            ...getPeriodStateAdapter(res),
        })
        // Perfil 1 admin y 6 invitado general no arman equipo de trabajo.
        if (![1, 6].includes(Number(sessionStore.profile?.profile?.profile_id))) {
            getTeamCount()
        }
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener datos del periodo:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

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
        throw 'ERROR: No se han podido obtener registros de equipos de trabajo:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}
</script>
<template>
    <v-container fluid class="pa-0">
        <!-- Breadcrum -->
        <UtilsUtilityBar :items="['Inicio']" />

        <v-row>
            <v-col>
                <Fachada />
            </v-col>
        </v-row>

        <v-row v-if="[2, 3, 4].includes(sessionStore.profile?.profile?.profile_id)">
            <Info />
        </v-row>

        <v-row class="ga-4 align-stretch">
            <v-col cols="12" md="8">
                <Estadisticas :search="profile_id === 7" />
            </v-col>
            <v-col>
                <Process />
            </v-col>
        </v-row>

        <v-row>
            <v-col cols="12" md="8">
                <Resources />
            </v-col>
            <v-col cols="12" md="4">
                <Faq />
            </v-col>
        </v-row>
    </v-container>
</template>
