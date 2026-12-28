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

const isNewCTD = () => isCtdProfile() && sessionStore.period?.teamCount === 0

// Ítems con `profiles` (menu.js) solo se muestran a esos perfiles; sin `profiles`, a todos.
const allowedProfile = (item) => !item.profiles || item.profiles.includes(readSessionProfileId())
</script>

<template>
    <v-container
        ref="sidebarRoot"
        :style="
            'min-height: calc(100vh - 167px); min-width: ' +
            (100 + sessionStore.size * 6) +
            'px; width: ' +
            (100 + sessionStore.size * 6) +
            'px'
        "
        class="bg-bgPrimary px-0 py-6 tablet"
    >
        <v-list :key="refresh" class="bg-bgPrimary px-2" density="compact" nav aria-label="Menú principal">
            <template v-for="(item, index) of menuItems" :key="index">
                <v-list-item
                    v-if="
                        sessionStore.route == '/auth/profile'
                            ? item.show_profile
                            : isNewCTD()
                              ? item.first_time_ctd
                              : item.show_sidebar
                    "
                    v-show="sessionStore.route != '/auth/profile' ? usePolicie(item.policie, sessionStore.all) : true"
                    @click="onDialog(item, index)"
                    class="my-3 pa-0"
                    :class="sessionStore.route != item.path ? 'bg-bgPrimary' : 'bg-c_primary'"
                    :style="'font-size: ' + (12 + sessionStore.size) + 'px; font-weight: 400; border-radius: 16px !important'"
                    :key="index"
                    :value="item.name"
                >
                    <div class="flex items-center justify-center text-center">
                        <div :style="'gap: 5px'" class="flex items-center justify-center px-0 pt-1">
                            <div class="w-full h-100 inline-flex">
                                <Icon
                                    :width="24 + sessionStore.size"
                                    :height="24 + sessionStore.size"
                                    :icon="item.icon"
                                    class="w-full"
                                    :style="'margin: 10px 0 0'"
                                ></Icon>
                                <div v-if="item.submenu" :style="'margin: 5px 0 0 38px; position: absolute'">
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
                            {{ item.label }}
                        </div>
                    </div>
                </v-list-item>

                <v-slide-x-transition>
                    <v-list
                        v-if="item.submenu"
                        v-show="showSubmenu"
                        :style="'background-color: var(--bgSubmenuSidebar) !important; border-radius:16px;'"
                        class="bg-bgPrimary px-0 py-0 my-4 flex gap-5"
                        density="compact"
                        nav
                    >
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
                                @click="() => onDialog(subitem, subindex)"
                                class="my-0"
                                :class="sessionStore.route != subitem.path ? 'bgSubmenuSidebar' : 'bg-c_primary'"
                                :style="
                                    'font-size: ' +
                                    (10 + sessionStore.size) +
                                    'px; font-weight: 400; border-radius: 16px !important'
                                "
                                :key="subindex"
                                :value="subitem.name"
                            >
                                <div class="flex items-center justify-center">
                                    <div :style="'gap: 5px'" class="flex items-center text-center justify-center pt-1">
                                        <Icon
                                            :width="20 + sessionStore.size"
                                            :height="20 + sessionStore.size"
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
