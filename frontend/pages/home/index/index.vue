<script setup>
import { usePeriodStatus } from '~/composables/usePeriodStatus'
import { useSessionStore } from '~/stores/session.store'
import Fachada from './components/Fachada.vue'
import Info from './components/Home/Info.vue'
import Estadisticas from './components/Statistics/StatisticsHome.vue'

/** new components */
import Resources from './components/Home/Resources.vue'
import Faq from './components/Home/Faq.vue'
import Process from './components/Home/Process.vue'

const sessionStore = useSessionStore()
const { loadPeriodStatus } = usePeriodStatus()

const { profile_id, is_first_login } = sessionStore.profile?.profile

const isNewCTD = ref(profile_id == 2 && sessionStore?.period?.teamCount < 1)
const showInfoSection = ref(profile_id == 2 || profile_id == 4)

onMounted(() => {
    loadPeriodStatus({ withTeam: true })
    sessionStore.setRoute('/home')
    sessionStore.setRefresh()
    window.sessionStorage.removeItem('oae_filter_record')
    window.sessionStorage.removeItem('oae_filter_record_name')
})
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
