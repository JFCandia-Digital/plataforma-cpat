<script setup>
import { safeRichText } from '~/helpers/richText'
import PeriodsTable from '~/components/management/PeriodsTable.vue'
import PeriodsActionsTable from './components/PeriodsActionsTable.vue'

import { useSessionStore } from '~/stores/session.store'
import { useRouter } from '#imports'
const router = useRouter()
const sessionStore = useSessionStore()

const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
const { data, pending, error, refresh } = await useFetch(API_BASE + '/contenidos/ayuda/' + 5, {
    headers: {
        'Content-Type': 'application/json',
        Authorization: 'Bearer ' + token,
        oae: `${sessionStore.profile.oae_id}`,
        rut: `${sessionStore.user.rut}`,
        perfil: `${sessionStore.profile?.profile?.profile_id}`,
    },
})

onBeforeMount(() => {
    if (!usePolicie('view_management')) router.push('/auth/access-denied')
})
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Procesos de actualización']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row class="ma-0" justify="space-between">
                    <v-col class="pa-0">
                        <TextsTitleSection v-show="data">{{ data.items[0].title }}</TextsTitleSection>
                        <TextsTextSection v-show="data" class="my-2">
                            <span v-html="safeRichText(data.items[0].content)"></span>
                        </TextsTextSection>
                        <TextsSubtitleSection class="my-5">Buscar Procesos de actualización</TextsSubtitleSection>
                        <periods-table
                            :actionsComponent="PeriodsActionsTable"
                            entityLabel="procesos"
                            startDateTitle="Fecha inicio"
                        />
                    </v-col>
                </v-row>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>
