<script setup>
import { getPeriodsStatusService } from '~/services/periods/getPeriodsStatus.service'
import { getPeriodStateAdapter } from '~/adapters/periods/getPeriodState.adapter'
import { logoutRedirectService } from '~/services/auth/logoutRedirect.service'
import { useSessionStore } from '~/stores/session.store'
import { useRecordStore } from '~/stores/record.store'
import { useRouter, useRoute } from '#imports'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { Icon } from '@iconify/vue'
import { getTeamService } from '~/services/team/getTeam.service'
import { getTeamAdapter } from '~/adapters/team/getTeam.adapter'
import { sessionHasOaeAndPerfil } from '~~/utils/sessionAuthHeaders'

const sessionStore = useSessionStore()
const recordStore = useRecordStore()
const router = useRouter()
const route = useRoute()

const isProfilePicker = () => route.path === '/auth/profile' || sessionStore.route === '/auth/profile'
const showDialog = ref(false)
const lastPath = ref('')
const browserType = ref('')

const logout = () => {
    logoutRedirectService()
    sessionStore.setRoute('/auth/logout')
    router.push('/auth/logout')
}

const returnDynamicText = (text = '', length = 20) => {
    return text.length >= 30 ? text.slice(0, length) + '...' : text
}

onMounted(() => {
    getPeriodData()
    const navigator = window.navigator.userAgent.toLowerCase()
    if (navigator.includes('chrome')) {
        browserType.value = 'chrome'
    } else {
        browserType.value = 'safari'
    }
})

const [loadingTeamData, callToFetchTeamData] = useFetchAndLoad()
const getTeamCount = () => {
    const fetch = async () => await callToFetchTeamData(getTeamService(sessionStore.profile.oae_id, sessionStore.user.rut))
    const success = (data) => {
        const formatData = getTeamAdapter(data.Items)
        const count = formatData.filter((obj) => obj.perfil_id === 3 || obj.perfil_id === 4 || obj.perfil_id === 8).length
        sessionStore.setPeriodActive({ ...sessionStore.period, teamCount: count })
        sessionStore.setTeamOae({ ...sessionStore.team, teamOae: formatData })
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener registros de equipos de trabajo:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const [loadingPeriodData, callToFetchPeriodData] = useFetchAndLoad()
const getPeriodData = () => {
    // /auth/profile aún no eligió OAE+perfil. Pegarle al API arma ?oae_id=undefined y, en GET de documento, 401 sin Bearer.
    if (isProfilePicker() || !sessionHasOaeAndPerfil(sessionStore.profile)) return
    const fetch = async () =>
        await callToFetchPeriodData(getPeriodsStatusService(sessionStore.profile.oae_id, sessionStore.user.rut))
    const success = (res) => {
        if (!res) return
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
        // Perfil 1 admin y 6 invitado general no arman equipo de trabajo.
        if (![1, 6].includes(Number(sessionStore.profile?.profile?.profile_id))) {
            getTeamCount()
        }
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener datos del periodo:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const goingTo = (path) => {
    window.sessionStorage.removeItem('oae_filter_record')
    window.sessionStorage.removeItem('oae_filter_record_name')
    if (recordStore.answersUnsaved) {
        lastPath.value = path
        showDialog.value = true
    } else {
        if (path) {
            router.push(path)
            sessionStore.setRoute(path)
        } else {
            lastPath.value = ''
            logout()
        }
    }
}

const onExit = () => {
    showDialog.value = false
    recordStore.removeRecord()
    if (lastPath.value) {
        router.push(lastPath.value)
        sessionStore.setRoute(lastPath.value)
    } else {
        logout()
    }
}
</script>

<template>
    <v-container :style="'height: 90px'" fluid class="bg-bgPrimary pa-1">
        <v-row justify="space-between">
            <v-col cols="auto" class="d-flex px-5 mx-2 py-6">
                <img src="/img/CPAT_logotipo.svg" alt="Logo CPAT" :class="browserType" />
            </v-col>
            <v-col cols="auto" class="px-10 gap-10 py-0 inline-flex items-center">
                <v-dialog v-model="showDialog" width="600">
                    <template v-slot:activator="{ props }">
                        <v-btn variant="text" icon="mdi:mdi-bell-outline">
                            <div class="inline-flex items-center">
                                <v-avatar color="red">
                                    <v-card-text
                                        v-if="sessionStore.user.short_name"
                                        class="text-white"
                                        :style="
                                            'font-size: ' + (sessionStore.size + 18) + 'px; font-weight: 500; margin-top: 2px'
                                        "
                                    >
                                        {{ sessionStore.user.short_name }}
                                    </v-card-text>
                                </v-avatar>
                                <div v-if="sessionStore.profile.oae" class="inline-flex gap-10 items-center">
                                    <div class="text-white flex ml-3 text-left gap-5">
                                        <p style="text-transform: initial !important; font-size: 12px">
                                            {{ sessionStore.user.name + ' ' + sessionStore.user.last_name }}
                                        </p>
                                        <p style="text-transform: initial !important; font-size: 12px; font-weight: 400">
                                            {{ returnDynamicText(sessionStore.profile.oae, 30) }}
                                        </p>
                                    </div>
                                    <Icon
                                        class="flex z-100"
                                        color="white"
                                        :width="20 + sessionStore.size"
                                        :height="20 + sessionStore.size"
                                        icon="fe:arrow-down"
                                    ></Icon>
                                </div>
                            </div>
                            <v-menu activator="parent">
                                <v-list density="compact">
                                    <v-list-item
                                        v-show="
                                            sessionStore.route != '/auth/profile' &&
                                            (sessionStore.profiles.length || sessionStore.profiles[0].profiles.length)
                                        "
                                    >
                                        <v-list-item-title
                                            @click="() => goingTo('/auth/profile')"
                                            class="inline-flex items-center gap-10 cursor-pointer"
                                            :style="'font-size:' + (16 + sessionStore.size) + 'px; font-weight: 500'"
                                        >
                                            <Icon
                                                :width="24 + sessionStore.size"
                                                :height="24 + sessionStore.size"
                                                icon="mdi:user-outline"
                                            ></Icon>
                                            Cambiar perfil
                                        </v-list-item-title>
                                    </v-list-item>
                                    <v-list-item v-show="sessionStore.route != '/auth/profile'">
                                        <v-list-item-title
                                            @click="() => goingTo('/help')"
                                            class="inline-flex items-center gap-10 cursor-pointer"
                                            :style="'font-size:' + (16 + sessionStore.size) + 'px; font-weight: 500'"
                                        >
                                            <Icon
                                                :width="24 + sessionStore.size"
                                                :height="24 + sessionStore.size"
                                                icon="ri:question-line"
                                            ></Icon>
                                            Ayuda
                                        </v-list-item-title>
                                    </v-list-item>
                                    <v-list-item>
                                        <v-list-item-title
                                            @click="() => goingTo()"
                                            class="inline-flex items-center gap-10 cursor-pointer"
                                            :style="'font-size:' + (16 + sessionStore.size) + 'px; font-weight: 500'"
                                        >
                                            <Icon
                                                :width="24 + sessionStore.size"
                                                :height="24 + sessionStore.size"
                                                icon="ph:power-bold"
                                            ></Icon>
                                            Cerrar sesión
                                        </v-list-item-title>
                                    </v-list-item>
                                </v-list>
                            </v-menu>
                        </v-btn>
                    </template>
                    <v-card class="py-2 text-text">
                        <v-card-text :style="'font-size: 18px !important; font-weight: 500;'">
                            ¿Estás seguro de querer salir del registro?
                        </v-card-text>
                        <v-divider></v-divider>
                        <v-card-text class="my-8 w-100 text-center">
                            Hay respuestas sin guardar en el registro actual
                        </v-card-text>
                        <v-card-actions>
                            <v-spacer></v-spacer>
                            <InputsBtnSecondary class="px-4" :event="() => (showDialog = false)"> Cancelar </InputsBtnSecondary>
                            <InputsBtnPrimary class="px-4" :event="onExit"> Salir</InputsBtnPrimary>
                        </v-card-actions>
                    </v-card>
                </v-dialog>
            </v-col>
        </v-row>
    </v-container>
</template>

<style lang="scss">
@use './settings';

.v-btn--icon.v-btn--density-default {
    width: auto;
    border-radius: 10px;
    padding: 5px 10px;
}

img.chrome {
    width: 85%;
}

img.safari {
    width: 70%;
}
</style>
