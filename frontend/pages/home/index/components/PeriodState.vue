<script setup>
import { Icon } from '@iconify/vue'
import moment from '~/utils/customMoment'
import ModalPeriodState from './ModalPeriodState.vue'
import { useAlertsStore } from '~/stores/alerts.store'
import { useSessionStore } from '~/stores/session.store'
import { getPeriodsStatusService } from '~/services/periods/getPeriodsStatus.service'
import { patchPeriodsOaesDetailService } from '~/services/periods/patchPeriodsOaesDetail.service'

const alertsStore = useAlertsStore()
const PeriodObject = ref({})
const loading = ref(false)
const sessionStore = useSessionStore()
const props = defineProps({
    useCase: { type: Object },
})

onMounted(() => {
    getPeriodData()
})

const dataProfiles = ref([
    { id: 2, name: 'coordinador_de_transformacion_digital' },
    { id: 3, name: 'autoridad_institucional' },
])

const dataState = ref([
    { id: null, name: 'No hay un período de actualización disponible' },
    { id: 1, name: 'En proceso' },
    { id: 2, name: 'En validación por la Autoridad' },
    { id: 3, name: 'Rechazada por la Autoridad' },
    { id: 4, name: 'Nómina formalizada' },
    { id: 5, name: 'Nómina actualizada' },
    { id: 6, name: 'En proceso' },
    { id: 7, name: 'Nómina actualizada' },
])

const [loadingPeriodData, callToFetchPeriodData] = useFetchAndLoad()
const getPeriodData = () => {
    loading.value = false
    const fetch = async () =>
        await callToFetchPeriodData(getPeriodsStatusService(sessionStore.profile?.oae_id, sessionStore.user.rut))
    const success = (res) => {
        const state_label = dataState.value.find((obj) => obj.id == res?.estado_id)?.name
        res.state_label = state_label
        PeriodObject.value = res
        loading.value = true
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener datos del periodo:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const [loadingTogglePeriod, callToFetchTogglePeriod] = useFetchAndLoad()
const setPeriodState = (state) => {
    // console.log("setPeriodState: ", state)
    const data = {
        habilitado: true,
        oae_id: sessionStore.profile?.oae_id,
        estado: state,
    }
    const fetch = async () =>
        await callToFetchTogglePeriod(
            patchPeriodsOaesDetailService(
                sessionStore.profile?.oae_id,
                sessionStore.user.rut,
                sessionStore.period?.periodo_id,
                data
            )
        )
    const success = (res) => {
        getPeriodData()
        alertsStore.setAlert({
            type: 'success',
            text: 'La institución fue actualizada exitosamente',
        })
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
                text: 'Ha habido un error al actualizar la institución',
            })
        }
        throw 'ERROR: No se ha podido cambiar el status del periodo:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const showMessage = () => {
    let message = ''
    if ([2, 3, 4, 5, 7].includes(PeriodObject.value?.estado_id)) {
        switch (PeriodObject.value?.estado_id) {
            case 2:
                message =
                    'La nómina de procedimientos administrativos y tramitaciones se encuentra en validación por la autoridad institucional'
                if (sessionStore.profile?.profile?.profile_id == 3) {
                    message =
                        'Puedes formalizar o rechazar la nómina de procedimientos administrativos y tramitaciones de tu institución'
                }
                break
            case 3:
                message =
                    'La Autoridad institucional ha rechazado la nómina de procedimientos administrativos y tramitaciones, el Coordinador de Transformación Digital puede revisar y volver a enviar a validación'
                break
            case 4:
                message =
                    'La nómina de procedimientos administrativos y tramitaciones fue formalizada por la Autoridad institucional'
                break
            case 5:
                message = 'La nómina de procedimientos administrativos y tramitaciones fue actualizada por tu institución'
                break
            case 7:
                message = 'La nómina de procedimientos administrativos y tramitaciones fue actualizada por tu institución'
                break
            default:
                break
        }
    } else {
        if (PeriodObject.value?.transacciones == true) {
            if (PeriodObject.value?.caracterizacion_completado == true && PeriodObject.value?.transacciones_completado == true) {
                if (PeriodObject.value?.perfil_cierre == 3) {
                    message =
                        'El Coordinador de Transformación Digital puede enviar la nómina de procedimientos administrativos y tramitaciones a la autoridad institucional'
                } else {
                    message =
                        'El Coordinador de Transformación Digital puede actualizar la nómina de procedimientos administrativos y tramitaciones'
                }
            } else {
                message = 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
            }
        } else {
            if (PeriodObject.value?.caracterizacion_completado == true) {
                if (PeriodObject.value?.perfil_cierre == 3) {
                    message =
                        'El Coordinador de Transformación Digital puede enviar la nómina de procedimientos administrativos y tramitaciones a la autoridad institucional'
                } else {
                    message =
                        'El Coordinador de Transformación Digital puede actualizar la nómina de procedimientos administrativos y tramitaciones'
                }
            } else {
                message = 'Puedes ingresar la información de tus procedimientos administrativos y otras tramitaciones'
            }
        }
    }
    return message
}
</script>

<template>
    <CardsSection>
        <TransitionsSlideX>
            <v-row>
                <v-col v-if="loading == true">
                    <!-- {{ PeriodObject }}  -->
                    <!-- <br><br> -->
                    <!-- Profile: {{ sessionStore.profile?.profile?.profile_id }} -->
                    <TextsTextSection v-show="PeriodObject?.habilitado" class="mt-5"> Fecha del periodo </TextsTextSection>
                    <TextsBigTextSection v-show="PeriodObject?.habilitado" class="mt-0">{{
                        customMoment.utc(PeriodObject?.fecha_inicio).format('DD/MM/YYYY HH:mm') +
                        ' al ' +
                        customMoment.utc(PeriodObject?.fecha_fin).format('DD/MM/YYYY HH:mm')
                    }}</TextsBigTextSection>
                    <TextsTextSection class="mt-5">Estado de la institución</TextsTextSection>
                    <div class="inline-flex items-center">
                        <div v-if="[1, 2, 4, 5, 6, 7].includes(PeriodObject?.estado_id)" class="point success"></div>
                        <div v-else class="point error"></div>
                        <TextsBigTextSection class="mt-0 ml-2">{{ PeriodObject.state_label }}</TextsBigTextSection>
                    </div>
                    <div>
                        <ModalPeriodState v-if="true" />
                    </div>

                    <div v-if="[1, 2, 3, 4, 6, 7, 8].includes(sessionStore.profile?.profile?.profile_id)">
                        <div
                            v-if="[1, 2, 3, 4, 5, 6, 7].includes(PeriodObject?.estado_id)"
                            :class="PeriodObject?.estado_id == 3 ? 'alert-error' : 'alert-success'"
                            class="mt-2 inline-flex items-center"
                        >
                            <TextsTextSection class="ml-3">
                                {{ showMessage() }}
                            </TextsTextSection>
                        </div>
                        <div v-else class="alert-error mt-3 inline-flex items-center">
                            <Icon
                                style="min-width: 30px"
                                :width="sessionStore.size + 30"
                                :height="sessionStore.size + 30"
                                icon="mdi:alert-circle-outline"
                                color="var(--text)"
                            ></Icon>
                            <TextsTextSection class="ml-3">
                                La información de la plataforma no puede actualizarse ya que no hay un periodo de actualización
                                vigente.
                            </TextsTextSection>
                        </div>
                    </div>

                    <v-row class="mt-3 buttons-" v-if="PeriodObject?.estado_id > 0">
                        <v-col class="mb-0 pb-0 gap-10 inline-flex" cols="auto">
                            <!-- transacciones: {{ PeriodObject?.transacciones }} <br>
                            caracterizacion: {{ PeriodObject?.caracterizacion_completado }} <br>
                            transacciones_completado: {{ PeriodObject?.transacciones_completado }} <br>
                            perfil_cierre: {{ PeriodObject?.perfil_cierre }} <br>
                            estado_id: {{ PeriodObject?.estado_id }} -->
                            <!-- caso CTD -->
                            <div v-if="sessionStore.profile?.profile?.profile_id == 2">
                                <InputsBtnPrimary
                                    v-if="
                                        PeriodObject?.transacciones == true
                                            ? PeriodObject?.caracterizacion_completado == true &&
                                              PeriodObject?.transacciones_completado == true &&
                                              [1, 3].includes(PeriodObject?.estado_id)
                                            : PeriodObject?.caracterizacion_completado == true &&
                                              [1, 3].includes(PeriodObject?.estado_id)
                                    "
                                    :event="
                                        PeriodObject?.perfil_cierre == 2
                                            ? () => setPeriodState('Enviado por el CTD')
                                            : () => setPeriodState('En validación por la autoridad')
                                    "
                                >
                                    <span v-if="PeriodObject?.perfil_cierre == 3">Enviar a validación</span>
                                    <span v-else>Enviar actualización</span>
                                </InputsBtnPrimary>
                                <InputsBtnPrimaryDisabled v-else>
                                    <span v-if="PeriodObject?.perfil_cierre == 3">Enviar a validación</span>
                                    <span v-else>Enviar actualización</span>
                                </InputsBtnPrimaryDisabled>
                            </div>

                            <!-- caso autoridad -->
                            <div v-if="sessionStore.profile?.profile?.profile_id == 3 && PeriodObject?.perfil_cierre == 3">
                                <InputsBtnPrimary
                                    v-if="
                                        PeriodObject?.transacciones == true
                                            ? PeriodObject?.caracterizacion_completado == true &&
                                              PeriodObject?.transacciones_completado == true &&
                                              PeriodObject?.estado_id == 2
                                            : PeriodObject?.caracterizacion_completado == true && PeriodObject?.estado_id == 2
                                    "
                                    :event="() => setPeriodState('Rechazado por la autoridad')"
                                    :other_class="'mr-3'"
                                >
                                    Rechazar nómina CPAT
                                </InputsBtnPrimary>
                                <InputsBtnPrimaryDisabled :other_class="'mr-3'" v-else>
                                    Rechazar nómina CPAT
                                </InputsBtnPrimaryDisabled>
                                <InputsBtnPrimary
                                    v-if="
                                        PeriodObject?.transacciones == true
                                            ? PeriodObject?.caracterizacion_completado == true &&
                                              PeriodObject?.transacciones_completado == true &&
                                              PeriodObject?.estado_id == 2
                                            : PeriodObject?.caracterizacion_completado == true && PeriodObject?.estado_id == 2
                                    "
                                    :event="() => setPeriodState('Aprobado por la autoridad')"
                                >
                                    Formalizar nómina
                                </InputsBtnPrimary>
                                <InputsBtnPrimaryDisabled v-else> Formalizar nómina </InputsBtnPrimaryDisabled>
                            </div>
                        </v-col>
                    </v-row>
                </v-col>
            </v-row>
        </TransitionsSlideX>
    </CardsSection>
</template>

<style lang="scss">
@use './settings';

.buttons- {
    justify-content: end;
}

.alert-success {
    width: 100%;
    height: auto;
    border: 2px solid #2f7d33;
    border-radius: 5px;
    padding: 15px;
}
.alert-error {
    width: 100%;
    height: auto;
    border: 2px solid #ccc;
    border-radius: 5px;
    padding: 15px;
}
.point {
    width: 10px;
    height: 10px;
    border-radius: 5px;
}
.success {
    background-color: #2f7d33;
}
.error {
    background-color: #ccc;
}
.card- {
    height: 100%;
}

@media (max-width: 1340px) {
}
</style>
