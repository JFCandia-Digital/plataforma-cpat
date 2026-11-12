<script setup>
import { safeRichText } from '~/helpers/richText'
import UploadTable from '~/components/management/UploadTable.vue'
import { useSessionStore } from '~/stores/session.store'
import { useRouter } from '#imports'
const router = useRouter()
const sessionStore = useSessionStore()
const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
const { data, pending, error, refresh } = await useFetch(API_BASE + '/contenidos/ayuda/' + 10, {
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

const tab_upload = ref(sessionStore.content)
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Carga masiva']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row class="ma-0" justify="space-between">
                    <v-col class="pa-0">
                        <TextsTitleSection v-show="data">{{ data.items[0].title }}</TextsTitleSection>
                        <TextsTextSection v-show="data" class="mt-2">
                            <span v-html="safeRichText(data.items[0].content)"></span>
                        </TextsTextSection>
                        <v-card class="mt-5 bg-main" elevation="0">
                            <v-tabs
                                style="margin-bottom: 20px"
                                class="tabs"
                                v-model="tab_upload"
                                color="var(--primary)"
                                align-tabs="center"
                            >
                                <v-tab class="tab_upload" value="users">Usuarios</v-tab>
                                <v-tab class="tab_upload" value="proceedings">Procedimientos y tramitaciones</v-tab>
                            </v-tabs>
                            <v-window v-model="tab_upload">
                                <v-window-item class="" value="users">
                                    <UploadTable
                                        modulo="usuarios"
                                        contentKey="users"
                                        newPath="/management/upload/newupload"
                                        buttonLabel="Cargar usuario"
                                    />
                                </v-window-item>
                                <v-window-item class="" value="proceedings">
                                    <UploadTable
                                        modulo="caracterizacion"
                                        contentKey="proceedings"
                                        newPath="/management/upload/newproceeding"
                                        buttonLabel="Cargar procedimiento"
                                    />
                                </v-window-item>
                            </v-window>
                        </v-card>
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

.tab_upload {
    width: 280px;
    text-transform: inherit;
    text-decoration: underline;
    font-size: 16px;
    font-weight: 400;
}

.v-slide-group-item--active {
    text-decoration: none;
}
</style>
