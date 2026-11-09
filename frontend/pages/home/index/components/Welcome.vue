<script setup>
import { getPeriodsStatusService } from '~/services/periods/getPeriodsStatus.service'
import { getPeriodStateAdapter } from '~/adapters/periods/getPeriodState.adapter'
import { getComplianceStatus } from '~/services/periods/getComplianceStatus.service'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { getTeamService } from '~/services/team/getTeam.service'
import { getTeamAdapter } from '~/adapters/team/getTeam.adapter'
import { useSessionStore } from '~/stores/session.store'
import moment from '~/utils/customMoment'
import { TransitionsSlideX } from '#components'
const sessionStore = useSessionStore()
const compliance = ref({})
const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
const { data, pending, error, refresh } = await useFetch(API_BASE + '/contenidos/ayuda/' + 1, {
    headers: {
        'Content-Type': 'application/json',
        Authorization: 'Bearer ' + token,
        oae: `${sessionStore.profile.oae_id}`,
        rut: `${sessionStore.user.rut}`,
        perfil: `${sessionStore.profile?.profile?.profile_id}`,
    },
})

onMounted(() => {
    getPeriodData()
    getCompliance()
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
        if (!getPeriodStateAdapter(res)?.habilitado) {
            sessionStore.setPeriodActive({
                ...sessionStore.period,
                habilitado: false,
                periodo_abierto: false,
            })
        }
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener datos del periodo:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const getCompliance = () => {
    const fetch = async () => await callToFetchPeriodData(getComplianceStatus(sessionStore.profile.oae_id, sessionStore.user.rut))
    const success = (res) => {
        compliance.value = res.estado ? res : {}
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener datos del periodo:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const getAbrev = () => {
    const firstLetterName = sessionStore.user.name.charAt(0)

    const firstLetterLastname = sessionStore.user.last_name.charAt(0)

    return `${firstLetterName}${firstLetterLastname}`
}

const profileName = ref([
    { id: 1, name: 'Administrador(a)' },
    { id: 2, name: 'Coordinador(a) de Transformación Digital' },
    { id: 3, name: 'Autoridad Institucional' },
    { id: 4, name: 'Editor(a)' },
    { id: 5, name: 'Encargado(a) del indicador' },
    { id: 6, name: 'Invitado(a) General' },
    { id: 7, name: 'Invitado(a) Ministerial' },
    { id: 8, name: 'Invitado(a) Institucional' },
])
</script>

<template>
    <div class="row">
        <v-col md="12" class="pa-0">
            <CardsSection>
                <TransitionsSlideX>
                    <v-row>
                        <v-col>
                            <div class="inline-flex">
                                <div class="ml-4">
                                    <div class="v-row">
                                        <v-col md="1">
                                            <span class="circle-label-profile mb-5">{{ getAbrev() }}</span>
                                        </v-col>
                                        <v-col md="11">
                                            <h2 color="c_primary" v-show="!!data">
                                                {{
                                                    sessionStore.user.name +
                                                    ' ' +
                                                    sessionStore.user.last_name +
                                                    ' te damos la bienvenida al CPAT'
                                                }}
                                            </h2>
                                            <v-chip color="c_primary" variant="outlined">
                                                {{
                                                    profileName.find((obj) => obj.id == sessionStore.profile?.profile?.profile_id)
                                                        ?.name
                                                }}
                                                -
                                                {{ sessionStore.profile.oae }}
                                            </v-chip>
                                        </v-col>
                                    </div>
                                </div>
                            </div>
                        </v-col>
                    </v-row>
                    <v-row>
                        <v-col>
                            <!-- <TextsTextSection class="mt-0" v-show="data">
                                {{ data?.items[0].content }}
                            </TextsTextSection> -->
                            <!-- <TextsTextSection v-show="sessionStore.period?.habilitado" class="mt-5">
                                Puedes actualizar la nómina de tu institución desde el
                                <b>
                                    {{
                                        moment(sessionStore.period?.fecha_inicio).format('DD/MM/YYYY') +
                                        ' al ' +
                                        moment(sessionStore.period?.fecha_fin).format('DD/MM/YYYY')
                                    }}
                                </b>
                            </TextsTextSection> -->
                        </v-col>
                    </v-row>
                </TransitionsSlideX>
            </CardsSection>
        </v-col>
        <!-- <v-col md="12">
            <CardsSection>
                <TransitionsSlideX>
                    <v-row no-gutters>
                        <v-col>
                            <TextsTitleSection> Ley de Transformación Digital </TextsTitleSection>
                        </v-col>
                    </v-row>
                    <v-row class="mt-4 mb-4 ml-3" no-gutters>
                        <v-col>
                            <v-row>
                                <span class="title--compliance">Fase de preparación:</span>
                                <span class="subtitle--compliance ml-2" v-if="compliance.fecha_cierre" v-html="'Cumplida'"></span>
                                <span class="subtitle--compliance ml-2" v-else v-html="'Pendiente'"></span>
                            </v-row>
                        </v-col>
                        <v-col>
                            <v-row>
                                <span class="title--compliance">Fecha:</span>
                                <span class="subtitle--compliance ml-2" v-if="compliance.fecha_cierre">
                                    {{ moment(compliance?.fecha_cierre).format('DD/MM/YYYY') }}
                                </span>
                            </v-row>
                        </v-col>
                    </v-row>
                </TransitionsSlideX>
            </CardsSection>
        </v-col> -->
    </div>
</template>

<style lang="scss">
.title--compliance {
    font-size: 16px;
    font-weight: 500;
}

.subtitle--compliance {
    font-size: 16px;
    font-weight: 400;
}

.circle-label-profile {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-width: 50px;
    height: 50px;
    border-radius: 47%;
    padding: 9px;
    background: rgb(15, 105, 196);
    color: white;
    font-size: 22px;
    font-weight: 600;
    margin: 0;
}
</style>
