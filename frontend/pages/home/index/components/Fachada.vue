<script setup>
import Welcome from './Welcome.vue'
import PeriodState from './PeriodState.vue'
import { useSessionStore } from '~/stores/session.store'
import DialogHome from './DialogHome.vue'
import { useAlertsStore } from '~/stores/alerts.store'
import { useRouter } from '#imports'
import { patchPeriodsOaesDetailService } from '~/services/periods/patchPeriodsOaesDetail.service'
import { getPeriodsStatusService } from '~/services/periods/getPeriodsStatus.service'
import { getPeriodStateAdapter } from '~/adapters/periods/getPeriodState.adapter'

const props = defineProps({
    reloadPage: { type: Function },
})

const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()
const router = useRouter()
const openDialog = ref(sessionStore?.period && sessionStore.period?.teamCount < 1)
const isNewCTD = () => {
    return (
        !!sessionStore.profile?.profile?.profile_id &&
        !!sessionStore.profile?.profile?.profile_id &&
        sessionStore.profile?.profile?.profile_id == 2 &&
        sessionStore?.period &&
        sessionStore.period?.teamCount < 1
    )
}

const handleDialog = (value) => {
    openDialog.value = value
}

const showPeriodState = () => {
    const profileAccepted = [
        'administrador',
        'autoridad_institucional',
        'coordinador_de_transformacion_digital',
        'editor',
        'invitado_institucional',
        'invitado_general',
    ]
    return profileAccepted.includes(sessionStore.profile?.profile?.name)
}
</script>

<template>
    <v-row v-if="isNewCTD()">
        <v-col sm="12" md="8">
            <Welcome />
        </v-col>
        <v-col v-if="isNewCTD()" md="4">
            <CardsSection>
                <v-card-title class="d-flex align-center ma-0 pa-1">
                    <v-progress-circular model-value="100" size="50" width="4" color="var(--primary)">
                        <TextsSubtitleSection> 1 </TextsSubtitleSection>
                    </v-progress-circular>
                    <TextsSubtitleSection class="mx-2"> Configurar equipo </TextsSubtitleSection>
                </v-card-title>
                <TextsTextSection class="my-3">
                    El coordinador/a debe crear a la autoridad institucional, editores y/o invitados para que se desplieguen las
                    otras secciones de la plataforma CPAT
                </TextsTextSection>
                <v-card-actions class="d-flex justify-end mt-9 mx-0 px-0 mb-2">
                    <InputsBtnPrimary
                        :icon="'gridicons:add-outline'"
                        :event="
                            () => {
                                sessionStore.setRoute('/team')
                                router.push('/team')
                            }
                        "
                    >
                        Crear equipo de trabajo
                    </InputsBtnPrimary>
                </v-card-actions>
            </CardsSection>
            <DialogHome :dialog="openDialog || openDialog === undefined" @closeModal="() => handleDialog(false)" />
        </v-col>
    </v-row>

    <v-row v-if="showPeriodState() && !isNewCTD()">
        <v-col sm="12">
            <Welcome />
        </v-col>
    </v-row>
    <v-row>
        <v-col sm="12">
            <PeriodState />
        </v-col>
    </v-row>
    <v-row v-if="!showPeriodState()">
        <v-col sm="12" lg="12">
            <Welcome />
        </v-col>
    </v-row>
</template>

<style lang="scss">
@use './settings';

.v-card {
    height: 100%;
}
</style>
