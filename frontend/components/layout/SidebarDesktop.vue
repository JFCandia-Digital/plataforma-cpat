<script setup>
import { useSidebarMenu } from '~/composables/useSidebarMenu'
import { useSidebarA11y } from '~/composables/useSidebarA11y'
import ConfirmDeleteDialog from '~/components/management/ConfirmDeleteDialog.vue'
import { usePolicie, readSessionProfileId } from '~/composables/usePolicie'
import { Icon } from '@iconify/vue'
import { menuItems } from '../layout/menu'

const { sessionStore, isCtdProfile, showSubmenu, refresh, showModalConfirm, toogleSubmenu, onDialog, onExit } = useSidebarMenu()
const sidebarRoot = ref(null)
useSidebarA11y(sidebarRoot, refresh, showSubmenu)

const isNewCTD = isCtdProfile

// Ítems con `profiles` (menu.js) solo se muestran a esos perfiles; sin `profiles`, a todos.
const allowedProfile = (item) => !item.profiles || item.profiles.includes(readSessionProfileId())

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
    return hasCtd && hasAI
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
        ref="sidebarRoot"
        :style="'min-height: calc(100vh - 167px); min-width: 270px; width: 270px'"
        class="bg-bgPrimary px-2 py-6 desktop"
    >
        <v-list :key="refresh" class="bg-bgPrimary" density="compact" nav aria-label="Menú principal">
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
                                @click.stop="toogleSubmenu"
                                v-show="!item.path"
                                :size="18 + sessionStore.size"
                                icon="mdi:mdi-menu-right"
                                role="button"
                                tabindex="0"
                                :aria-expanded="showSubmenu"
                                :aria-label="showSubmenu ? 'Cerrar submenú Gestión' : 'Abrir submenú Gestión'"
                                @keydown.enter.prevent="toogleSubmenu"
                                @keydown.space.prevent="toogleSubmenu"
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
                                v-show="usePolicie(subitem.policie) && allowedProfile(subitem)"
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

    <ConfirmDeleteDialog
        v-model="showModalConfirm"
        title="¿Estás seguro de querer salir del registro?"
        detail="Hay respuestas sin guardar en el registro actual"
        confirmLabel="Salir"
        :onConfirm="onExit"
    />
</template>

<style>
a {
    color: white;
    text-decoration: none;
}
</style>
