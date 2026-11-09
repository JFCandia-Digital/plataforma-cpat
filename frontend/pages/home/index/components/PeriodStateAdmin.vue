<script setup>
import { getPeriodsStatusService } from '~/services/periods/getPeriodsStatus.service'
import { getPeriodStateAdapter } from '~/adapters/periods/getPeriodState.adapter'
import { Icon } from '@iconify/vue'
import { useAsync } from '~/composables/useAsync'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useSessionStore } from '~/stores/session.store'
import { useAlertsStore } from '~/stores/alerts.store'
import { getInstitutionsService } from '~/services/users/getInstitutions.service'
import moment from '~/utils/customMoment'

const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()

const oaes_list = ref([])
const oae_id = ref(sessionStore.profile?.oae_id)
const oae_state = ref({})

onMounted(() => {
    getOaes()
    getPeriodData(oae_id.value)
})

const [loadingGetOaes, callToFetchGetOaes] = useFetchAndLoad()
const getOaes = () => {
    const fetch = async () => await callToFetchGetOaes(getInstitutionsService())
    const success = (res) => {
        const data = res.Items
        oaes_list.value = data.map((obj) => ({
            title: obj.descripcion,
            value: obj.id,
        }))
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener las instituciones:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const setOae = (name, oae) => {
    const new_oae_id = oaes_list.value.find((obj) => obj.title == oae)?.value
    oae_id.value = new_oae_id
    getPeriodData(new_oae_id)
}

const getOae = () => {
    const name = oaes_list.value.find((obj) => obj.value == oae_id.value)?.title
    return name
}

const isState = (state) => {
    if (state == 'En proceso' && oae_state.value.estado == 'En proceso') return true
    if (state == 'En proceso' && oae_state.value.estado == 'Habilitado por la DGD') return true
    if (state == 'En proceso' && oae_state.value.estado == 'Rechazado por la autoridad') return true
    if (state == 'Enviado por el CTD' && oae_state.value.estado == 'En validación por la autoridad') return true
    if (state == 'Formalizado por la Autoridad Institucional' && oae_state.value.estado == 'Aprobado por la autoridad')
        return true
    if (state == 'Período cerrado' && oae_state.value.estado == 'Cerrado por la DGD') return true
    return false
}

const [loadingPeriodData, callToFetchPeriodData] = useFetchAndLoad()
const getPeriodData = (new_oae_id) => {
    const fetch = async () =>
        await callToFetchPeriodData(getPeriodsStatusService(sessionStore.profile.oae_id, sessionStore.user.rut, new_oae_id))
    const success = (res) => {
        oae_state.value = getPeriodStateAdapter(res)
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener datos del periodo:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <CardsSection>
        <v-row>
            <v-col>
                <TextsTitleSection>Estado de avance institución</TextsTitleSection>
            </v-col>
        </v-row>
        <v-row v-show="!sessionStore.period?.habilitado">
            <v-col>
                <div class="inline-flex items-center">
                    <div class="point error"></div>
                    <TextsBigTextSection class="mt-0 ml-2">Error</TextsBigTextSection>
                </div>
            </v-col>
        </v-row>
        <v-row v-show="sessionStore.period?.habilitado">
            <v-col sm="12" v-if="oaes_list.length">
                <InputsAutocomplete
                    :name="'oae'"
                    :columnName="'title'"
                    :columnValue="'title'"
                    :items="oaes_list"
                    :loading="loadingGetOaes"
                    :disabled="!loadingGetOaes"
                    :event="setOae"
                    :value="getOae()"
                    :hideDetails="true"
                    aria-label="Seleccionar institución"
                ></InputsAutocomplete>
                <TextsTextSection class="ml-3 mt-1">Seleccionar institución</TextsTextSection>
            </v-col>
        </v-row>
        <v-row v-show="sessionStore.period?.habilitado" class="mt-3" v-if="oaes_list.length">
            <v-col cols="auto" xs="6" md="4">
                <TextsTextSection class="mt-2">Institución </TextsTextSection>
                <TextsBigTextSection v-if="Object.keys(oae_state).length">{{ oae_state?.oae }}</TextsBigTextSection>
            </v-col>
            <v-col cols="auto" xs="6" md="4">
                <TextsTextSection class="mt-2"> Fecha del periodo </TextsTextSection>
                <TextsBigTextSection v-if="Object.keys(oae_state).length" class="mt-0">{{
                    moment(oae_state?.fecha_inicio).format('DD/MM/YYYY') +
                    ' al ' +
                    moment(oae_state?.fecha_fin).format('DD/MM/YYYY')
                }}</TextsBigTextSection>
            </v-col>
            <v-col cols="auto"></v-col>
        </v-row>

        <v-row v-show="sessionStore.period?.habilitado" v-if="Object.keys(oae_state).length">
            <v-col>
                <div class="alert-success mt-2 inline-flex items-center">
                    <Icon
                        style="min-width: 30px"
                        :width="sessionStore.size + 30"
                        :height="sessionStore.size + 30"
                        icon="mdi:success-circle-outline"
                        color="#2F7D33"
                    ></Icon>
                    <TextsTextSection class="ml-3">
                        Cuando todos los registros se encuentren actualizados (todos los PA y tramitaciones del módulo Registro en
                        estado completo), se desplegará para el CTD un botón de envío, con el cuál podrá enviar su propuesta a
                        validación de su Autoridad Institucional.
                    </TextsTextSection>
                </div>
            </v-col>
        </v-row>
        <v-row v-show="!sessionStore.period?.habilitado" v-if="Object.keys(oae_state).length">
            <v-col>
                <div class="alert-error mt-2 inline-flex items-center">
                    <Icon
                        style="min-width: 30px"
                        :width="sessionStore.size + 30"
                        :height="sessionStore.size + 30"
                        icon="mdi:alert-circle-outline"
                        color="var(--text)"
                    ></Icon>
                    <TextsTextSection class="ml-3"> No hay ningún periodo abierto. </TextsTextSection>
                </div>
            </v-col>
        </v-row>
    </CardsSection>
</template>

<style lang="scss">
@use './settings';

.shape {
    display: flex;
    flex-direction: column;
}

.estado-actual {
    background-color: var(--softPrimary);
}

.shape .top {
    width: fit-content;
    min-width: 50px;
    height: 19px;
    border-top-width: 1px;
    border-right-width: 1px;
    border-bottom-width: 0px;
    border-left-width: 1px;
    border-style: solid;
    border-color: var(--primary);
    -webkit-transform: skew(30deg);
    -moz-transform: skew(30deg);
    -ms-transform: skew(30deg);
    -o-transform: skew(30deg);
    transform: skew(30deg);
    padding: 0 15px;
}

.shape .bottom {
    width: fit-content;
    min-width: 50px;
    height: 19px;
    border-top-width: 0px;
    border-right-width: 1px;
    border-bottom-width: 1px;
    border-left-width: 1px;
    border-style: solid;
    border-color: var(--primary);
    -webkit-transform: skew(-30deg);
    -moz-transform: skew(30deg);
    -ms-transform: skew(-30deg);
    -o-transform: skew(-30deg);
    transform: skew(-30deg);
    padding: 0 15px;
    z-index: -1;
}

.shape .text {
    position: absolute;
    color: var(--textTitle);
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
.success {
    background-color: #2e7d32;
}
.error {
    background-color: #ccc;
}

.point {
    width: 10px;
    height: 10px;
    border-radius: 5px;
}
</style>
