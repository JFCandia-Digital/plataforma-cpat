<template>
    <BackgroundTaskPage
        :helpId="24"
        breadcrumb="Actualización de Códigos"
        buttonLabel="Actualizar códigos"
        :startService="updateCodesService"
        :statusService="getCodesStatusService"
        errorText="Ha habido un error al actualizar los códigos"
    />
</template>

<script setup>
import BackgroundTaskPage from '~/components/management/BackgroundTaskPage.vue'
import { updateCodesService } from '~/services/codes/updateCodes.service'
import { getCodesStatusService } from '~/services/codes/getCodesStatus.service'
</script>
