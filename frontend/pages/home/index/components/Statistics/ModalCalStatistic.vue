<script setup>
import { Icon } from '@iconify/vue'
const showModalCalculate = ref(false)

const openDialog = () => {
    showModalCalculate.value = true
}
</script>

<template>
    <v-dialog v-model="showModalCalculate" width="60%">
        <!-- <template v-slot:activator="{ props }">
            <InputsBtnTerciary
                class="mt-2 px-0"
                :event="openDialog"
                :disabled="showModalCalculate"
                :loading="showModalCalculate"
            >
                ¿Cómo se calcula?
            </InputsBtnTerciary>
        </template> -->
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
                    <v-card-text :style="'font-size: 18px !important; font-weight: 500;'">
                        Procedimiento Administrativo electrónico en el CPAT
                        <!-- Soporte electrónico -->
                    </v-card-text>
                </v-col>
                <v-col cols="auto" class="inline-flex items-center">
                    <v-icon
                        size="small"
                        @click="() => (showModalCalculate = false)"
                        icon="mdi:mdi-close"
                        color="text-title"
                    ></v-icon>
                </v-col>
            </v-row>
            <v-divider></v-divider>
            <v-card-text class="mt-8 w-100 py-1">
                <b>Medición del estándar de la Ley de Transformación Digital</b> <br />
                Para que un procedimiento administrativo (ya sea de función común o específica) se considere en cumplimiento del
                estándar Ley de Transformación Digital, se consideran los siguientes estándares en base a lo informado por cada
                institución en en el CPAT:
            </v-card-text>
            <v-card-text class="mt-0 ml-4">
                <b>&bull;Todas las etapas son digitales a través de plataformas electrónicas:</b>
                Se caracteriza en el nivel 5 de digitalización.
            </v-card-text>
            <v-card-text class="mt-0 ml-4">
                <b>&bull; Comunicaciones oficiales electrónicas:</b> Envía y recibe sus comunicaciones oficiales mediante la
                plataforma DocDigital y/o deja trazabilidad en ella, por ejemplo: oficios, convenios, resoluciones, decretos,
                entre otros.
            </v-card-text>
            <v-card-text class="mt-0 ml-4">
                <b>&bull; Ingreso de solicitudes:</b> El ingreso de las solicitudes que formen parte del procedimiento
                administrativo deben realizarse por medios electrónicos.
            </v-card-text>
            <v-card-text class="mt-0 ml-4">
                <b>&bull; Expediente electrónico:</b> Dispone de un expediente electrónico, al que tienen acceso permanente los
                interesados, que almacena todo lo que acontece durante la tramitación del procedimiento administrativo: documentos
                presentados por los interesados, por terceros y por otros órganos públicos, las actuaciones, los documentos y
                resoluciones que el órgano remita a los interesados, a terceros o a otros órganos públicos y las notificaciones y
                comunicaciones a que éstas den lugar.
            </v-card-text>
            <v-card-text class="mt-0 ml-4">
                <b>&bull; Interoperabilidad electrónica:</b> En caso de requerir datos, documentos o expedientes para la
                tramitación de un procedimiento administrativo, los obtiene por la Red de interoperabilidad del Estado o deja
                trazabilidad en esta.
            </v-card-text>
            <v-card-text class="mt-0 ml-4">
                <b>&bull; Notificaciones electrónicas:</b> En caso de requerir enviar notificaciones a los interesados, las envía
                electrónicamente a través de la plataforma de notificaciones o deja trazabilidad en esta (Este criterio será
                gradual en función de la existencia de la plataforma de Notificaciones de la SGD, por ahora CPAT valida las
                opciones de envío por "medios electrónicos" o "ambos medios" para todas las etapas identificadas).
            </v-card-text>
            <v-card-text class="mt-0 ml-4">
                <b>&bull; Autenticación digital*:</b> En caso de requerir autenticación digital, utiliza los mecanismos oficiales
                de autenticación de ClaveÚnica y/o Clave Tributaria. <br />
                *Este estándar será atribuible sólo a los procedimientos administrativos caracterizados como función específica.
            </v-card-text>
            <v-card-text class="mt-0 ml-4">
                Para que una otra tramitación se considere digital debe cumplir la siguiente condición: <br />
                <b>- Todas las etapas son digitales a través de plataformas electrónicas:</b>
                Se caracteriza en el nivel 5 de digitalización.
            </v-card-text>
            <v-card-actions>
                <v-spacer></v-spacer>
                <InputsBtnTerciary class="px-4" :event="() => (showModalCalculate = false)"> Cerrar </InputsBtnTerciary>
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
