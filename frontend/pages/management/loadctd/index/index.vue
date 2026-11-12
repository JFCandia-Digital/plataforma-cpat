<template>
    <BackgroundTaskPage
        :helpId="20"
        breadcrumb="Actualización CTD"
        buttonLabel="Actualizar perfiles CTD"
        :startService="updateCtdService"
        :statusService="getCtdStatusService"
        errorText="Ha habido un error al actualizar los CTD"
    />
</template>

<script setup>
import BackgroundTaskPage from '~/components/management/BackgroundTaskPage.vue'
import { updateCtdService } from '~/services/ctd/updateCtd.service'
import { getCtdStatusService } from '~/services/ctd/getCtdStatus.service'
</script>
