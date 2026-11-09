<script setup>
import { usePolicie } from '~/composables/usePolicie'
import { Icon } from '@iconify/vue'
import { logoutRedirectService } from '~/services/auth/logoutRedirect.service'
import { useSessionStore } from '~~/stores/session.store'
import { useRecordStore } from '~/stores/record.store'
import { useRouter } from 'nuxt/app'
import { menuItems } from '../layout/menu'

const sessionStore = useSessionStore()
const recordStore = useRecordStore()
const showSubmenu = ref(false)
const router = useRouter()
const localPath = ref(null)
const refresh = ref(0)

const showModalConfirm = ref(false)
const view = ref('')

onMounted(() => {
    localPath.value = window.process && window.location.pathname
    if (sessionStore.route.includes('management')) showSubmenu.value = true
    setTimeout(() => {
        refresh.value++
    }, 1500)
})

const toogleSubmenu = () => {
    showSubmenu.value = !showSubmenu.value
}

const onDialog = (item) => {
    if (item.path != null) {
        if (recordStore.answersUnsaved) {
            showModalConfirm.value = true
            view.value = item.path
        } else {
            onClick(item)
        }
        return
    }
    toogleSubmenu()
}

const onClick = (item) => {
    if (item?.logout) {
        logoutRedirectService()
        router.push(item?.path)
        sessionStore.setRoute(item?.path)
    }

    if (item.path) {
        if (!item.path.includes('management')) {
            showSubmenu.value = false
        }

        router.push(item.path)
        sessionStore.setRoute(item.path)
    } else {
        toogleSubmenu()
    }
}

const onExit = () => {
    showModalConfirm.value = false
    recordStore.removeRecord()
    router.push(view.value)
    sessionStore.setRoute(view.value)
}

const isNewCTD = () => {
    return (
        !!sessionStore.profile?.profile?.profile_id &&
        !!sessionStore.profile?.profile?.profile_id &&
        sessionStore.profile?.profile?.profile_id == 2
    )
}

const isCompleteTeam = () => {
    let hasCtd = false
    let hasAI = false
    if (sessionStore.team?.teamOae) {
        const teamList = sessionStore.team?.teamOae
        for (let item of teamList) {
            if (item.perfil_id === 2) {
                // se verifica que en el equipo exista un CTD
                hasCtd = true
            }
            if (item.perfil_id === 3) {
                /* se verifica que en el equipo exista un perfil AI */
                hasAI = true
            }
        }
    }
    return hasCtd && hasAI ? true : false
}

const canView = (item) => {
    if (sessionStore.route == '/auth/profile') {
        return item.show_profile
    } else {
        if ([1, 6].includes(sessionStore.profile?.profile?.profile_id)) {
            return item.show_sidebar
        }
        if (isCompleteTeam()) {
            return item.show_sidebar
        } else {
            return item.first_time_ctd
        }
    }
}
</script>

<template>
    <v-container
        :style="'min-height: calc(100vh - 167px); min-width: 270px; width: 270px'"
        class="bg-bgPrimary px-2 py-6 desktop"
    >
        <v-list :key="refresh" class="bg-bgPrimary" density="compact" nav>
            <template v-for="(item, index) of menuItems" :key="index">
                <v-list-item
                    v-if="canView(item)"
                    v-show="sessionStore.route != '/auth/profile' ? usePolicie(item.policie, sessionStore.all) : true"
                    @click="onDialog(item)"
                    :class="sessionStore.route != item.path ? 'bg-bgPrimary pa-0 my-3' : 'bg-c_primary pa-0 my-3'"
                    :style="'font-size: ' + (14 + sessionStore.size) + 'px; font-weight: 400; border-radius: 16px !important'"
                    :key="index"
                    :value="item.name"
                >
                    <div class="inline-flex items-center justify-between">
                        <div class="inline-flex items-center gap-10 px-2 pt-1">
                            <div style="width: 24px">
                                <Icon
                                    :width="24 + sessionStore.size"
                                    :height="24 + sessionStore.size"
                                    :icon="item.icon"
                                    :style="'margin: 10px 0 0'"
                                ></Icon>
                            </div>
                            {{ item.label }}
                        </div>
                        <div v-if="item.submenu" :style="'margin-left: 110px;'">
                            <v-icon
                                @click="toogleSubmenu"
                                v-show="!item.path"
                                :size="18 + sessionStore.size"
                                icon="mdi:mdi-menu-right"
                            ></v-icon>
                        </div>
                    </div>
                </v-list-item>

                <v-slide-x-transition>
                    <v-list v-if="item.submenu" v-show="showSubmenu" class="bg-bgPrimary px-6 py-0" density="compact" nav>
                        <template v-for="(subitem, subindex) of item.submenu" :key="subindex">
                            <v-list-item
                                v-if="
                                    sessionStore.route == '/auth/profile'
                                        ? item.show_profile
                                        : isNewCTD()
                                          ? item.first_time_ctd
                                          : item.show_sidebar
                                "
                                v-show="usePolicie(subitem.policie)"
                                @click="() => onDialog(subitem)"
                                :class="sessionStore.route != subitem.path ? 'bg-bgPrimary pa-0 my-2' : 'bg-c_primary pa-0 my-2'"
                                :style="
                                    'font-size: ' +
                                    (12 + sessionStore.size) +
                                    'px; font-weight: 400; border-radius: 16px !important'
                                "
                                :key="subindex"
                                :value="subitem.name"
                            >
                                <div class="inline-flex items-center">
                                    <div class="inline-flex items-center gap-10 px-3 pt-1">
                                        <Icon
                                            :width="24 + sessionStore.size"
                                            :height="24 + sessionStore.size"
                                            :icon="subitem.icon"
                                            :style="'margin: 10px 0 0;'"
                                        ></Icon>
                                        <div class="pt-1">
                                            {{ subitem.label }}
                                        </div>
                                    </div>
                                </div>
                            </v-list-item>
                        </template>
                    </v-list>
                </v-slide-x-transition>
            </template>
        </v-list>
    </v-container>

    <v-dialog v-model="showModalConfirm" width="600">
        <v-card class="py-2 text-text">
            <v-card-text :style="'font-size: 18px !important; font-weight: 500;'">
                ¿Estás seguro de querer salir del registro?
            </v-card-text>
            <v-divider></v-divider>
            <v-card-text class="my-8 w-100 text-center"> Hay respuestas sin guardar en el registro actual </v-card-text>
            <v-card-actions>
                <v-spacer></v-spacer>
                <InputsBtnSecondary class="px-4" :event="() => (showModalConfirm = false)"> Cancelar </InputsBtnSecondary>
                <InputsBtnPrimary class="px-4" :event="() => onExit()"> Salir</InputsBtnPrimary>
            </v-card-actions>
        </v-card>
    </v-dialog>
</template>

<style>
a {
    color: white;
    text-decoration: none;
}
</style>
