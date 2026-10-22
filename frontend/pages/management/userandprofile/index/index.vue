<script setup>
import { safeRichText } from '~/helpers/richText'
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'
import UserTable from './components/UserTable'
import ProfileTable from './components/ProfileTable'
import { useRouter } from '#imports'
const router = useRouter()
const tab = ref(null)

import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()
const env = useRuntimeConfig()
const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
const { data, pending, error, refresh } = await useFetch(env.public.API_CONTENIDOS + '/contenidos/ayuda/' + 3, {
    headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + token,
        'oae': `${sessionStore.profile.oae_id}`,
        'rut': `${sessionStore.user.rut}`,
        'perfil': `${sessionStore.profile?.profile?.profile_id}`,
    },
})

onBeforeMount(() => {
    if (!usePolicie('view_management')) router.push('/auth/access-denied')
})
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Usuarios y perfiles']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row class="ma-0" justify="space-between">
                    <v-col class="pa-0">
                        <TextsTitleSection v-show="data">{{ data.items[0].title }} </TextsTitleSection>
                        <TextsTextSection v-show="data" class="mt-5">
                            <span v-html="safeRichText(data.items[0].content)"></span>
                            <v-card class="mt-5 bg-main" elevation="0">
                                <v-tabs
                                    style="margin-bottom: 20px"
                                    class="tabs"
                                    v-model="tab"
                                    color="var(--primary)"
                                    align-tabs="center"
                                >
                                    <v-tab class="tab" value="one">Usuarios</v-tab>
                                    <v-tab class="tab" value="two">Perfiles</v-tab>
                                </v-tabs>
                                <v-window v-model="tab">
                                    <v-window-item class="" value="one">
                                        <UserTable />
                                    </v-window-item>

                                    <v-window-item class="" value="two">
                                        <ProfileTable />
                                    </v-window-item>
                                </v-window>
                            </v-card>
                        </TextsTextSection>
                    </v-col>
                </v-row>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>

<style lang="scss">
.tabs {
    border-bottom: 1px solid #bbb;
    box-sizing: border-box;
    .v-slide-group__content {
        flex: 0 0;
    }
}

.v-tab__slider {
    min-height: 4px !important;
    z-index: 1000;
}

.tab {
    width: 200px;
    text-transform: inherit;
    text-decoration: underline;
    font-size: 16px;
    font-weight: 400;
}

.v-slide-group-item--active {
    text-decoration: none;
}
</style>
