<template>
    <BackgroundTaskPage
        :helpId="23"
        breadcrumb="Etapas de notificaciones"
        buttonLabel="Sincronizar etapas notificación"
        :startService="updateEtapasService"
        :statusService="getEtapasStatusService"
        errorText="Ha habido un error al sincronizar etapas"
    />
</template>

<script setup>
import BackgroundTaskPage from '~/components/management/BackgroundTaskPage.vue'
import { updateEtapasService } from '~/services/ctd/updateCtd.service'
import { getEtapasStatusService } from '~/services/ctd/getCtdStatus.service'
</script>
