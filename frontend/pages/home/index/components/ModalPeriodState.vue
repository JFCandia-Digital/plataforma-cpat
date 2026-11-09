<script setup>
import { Icon } from '@iconify/vue'
const textDetailPeriodDialog = ref(false)

const openDialog = () => {
    textDetailPeriodDialog.value = true
}
</script>

<template>
    <v-dialog v-model="textDetailPeriodDialog" width="800">
        <template v-slot:activator="{ props }">
            <InputsBtnTerciary
                class="mt-2 px-0"
                :event="openDialog"
                :disabled="textDetailPeriodDialog"
                :loading="textDetailPeriodDialog"
                >Ver detalles del estado
            </InputsBtnTerciary>
        </template>
        <v-card class="py-2 text-text">
            <v-row justify="space-between" class="mx-4">
                <v-col cols="auto" class="inline-flex items-center">
                    <Icon
                        style="min-width: 24px"
                        :width="24"
                        :height="24"
                        icon="material-symbols:help-outline"
                        color="text-title"
                    ></Icon>
                    <v-card-text :style="'font-size: 18px !important; font-weight: 500;'"> Estado de Avance </v-card-text>
                </v-col>
                <v-col cols="auto" class="inline-flex items-center">
                    <v-icon
                        size="small"
                        @click="() => (textDetailPeriodDialog = false)"
                        icon="mdi:mdi-close"
                        color="text-title"
                    ></v-icon>
                </v-col>
            </v-row>
            <v-divider></v-divider>
            <v-card-text class="mt-8 w-100 py-1">
                El "estado de la institución" corresponde al avance que ésta lleve en un proceso de actualización de la plataforma
                del CPAT. Pueden indicarse los siguientes estados:
            </v-card-text>

            <v-card-text class="mt-0 ml-4">
                <b>&bull; Estado "No hay un período de actualización disponible":</b>
                Cuando no exista un período de actualización de la plataforma, la información podrá visualizarse, pero no
                editarse.
            </v-card-text>

            <v-card-text class="mt-0 ml-4">
                <b>&bull; Estado "En proceso":</b> Cuando existe un período de actualización de la plataforma, en el cual se puede
                ingresar y/o editar la información de la nómina de registros. Cuando todos los registros se encuentren en 100% de
                completitud se habilitará un botón para validar la nómina y enviar a la autoridad institucional o a la Secretaría
                de Gobierno Digital (SGD) según corresponda al proceso.
            </v-card-text>

            <v-card-text class="mt-0 ml-4">
                <b>&bull; Estado "El validación de la autoridad": </b> Cuando el Coordinador(a) de Transformación digital envía la
                nómina a validación de la autoridad institucional. En esta etapa la autoridad debe ingresar y formalizar la nómina
                enviando a la SGD.
            </v-card-text>

            <v-card-text class="mt-0 ml-4">
                <b>&bull;Estado "Rechazado por la Autoridad": </b> Cuando la autoridad institucional no aprueba la nómina y
                rechaza su formalización, esto habilita nuevamente el flujo de edición para los perfiles de editores y
                coordinadores de transformación digital.
            </v-card-text>

            <v-card-text class="mt-0 ml-4">
                <b>&bull;Estado "Nómina Formalizada": </b> Cuando la autoridad institucional aprueba la nómina y la formaliza
                enviándola a Gobierno Digital. Este envío marca el cumplimiento del hito de la fase de preparación de la
                implementación de la Ley de Transformación Digital. En este estado la institución no puede hacer más
                modificaciones en la plataforma.
            </v-card-text>

            <v-card-text class="mt-0 ml-4">
                <b>&bull;Estado "Nómina actualizada": </b> Cuando el Coordinador de Transformación Digital envía la actualización
                de la nómina oficial a Gobierno Digital. En este estado la institución no puede hacer más modificaciones en la
                plataforma.
            </v-card-text>

            <v-card-actions>
                <v-spacer></v-spacer>
                <InputsBtnTerciary class="px-4" :event="() => (textDetailPeriodDialog = false)"> Cerrar </InputsBtnTerciary>
            </v-card-actions>
        </v-card>
    </v-dialog>
</template>

<style lang="scss">
@use './settings';

.v-card-text {
    line-height: 1.5em !important;
}
</style>
