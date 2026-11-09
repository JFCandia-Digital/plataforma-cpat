<script setup>
import { safeRichText } from '~/helpers/richText'
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useRouter } from '#imports'
import FlowUploadFile from './components/FlowUploadFile.vue'
import { getInstitutionsTransactionsService } from '~~/services/transactions'
import { useSessionStore } from '~/stores/session.store'

const sessionStore = useSessionStore()
const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
const {
    data: datatitle,
    pending,
    error,
    refresh: refreshtitle,
} = await useFetch(API_BASE + '/contenidos/ayuda/' + 12, {
    headers: {
        'Content-Type': 'application/json',
        Authorization: 'Bearer ' + token,
        oae: `${sessionStore.profile.oae_id}`,
        rut: `${sessionStore.user.rut}`,
        perfil: `${sessionStore.profile?.profile?.profile_id}`,
    },
})

const router = useRouter()
const data = ref([{}])
const refresh = ref(0)
const data_selected = ref()
const show_selected = ref(false)
const [loading, callToFetch] = useFetchAndLoad()

onBeforeMount(() => {
    if (!usePolicie('view_transactions') || blockedByMissingTeam(sessionStore.period)) router.push('/auth/access-denied')
    sessionStore.setTransactionFilter(sessionStore.profile.oae_id)
})

onMounted(() => {
    const pid = Number(sessionStore.profile?.profile?.profile_id)
    if ([1, 6, 7].includes(pid)) {
        getData()
        return
    }
    show_selected.value = false
})

const refreshOae = () => {
    sessionStore.setTransactionFilter(data.value[0]?.id)
    refresh.value = refresh.value + 1
}

const getData = () => {
    const fetch = async () => await callToFetch(getInstitutionsTransactionsService())
    const success = (res) => {
        let res_filtered = res.filter((value) => Object.keys(value).length !== 0)
        const oae_father = {
            id: sessionStore.profile.oae_id,
            descripcion: sessionStore.profile.oae,
        }
        data.value = res_filtered
        show_selected.value = true
        //sessionStore.setTransactionFilter(data.value[0]?.id)
        if (res_filtered.length !== 0) {
            data_selected.value = data.value[0]
            refreshOae()
        }
    }
    const failed = (err) => {
        throw 'Error al obtener los datos de transacciones:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Transacciones']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row justify="space-between">
                    <v-col sm="12">
                        <TextsTitleSection v-show="datatitle?.items?.[0]?.title"
                            >{{ datatitle?.items?.[0]?.title }}
                        </TextsTitleSection>
                        <TextsTextSection v-show="datatitle?.items?.[0]" style="margin: 8px 0px !important">
                            <!-- {{datatitle.items[0].content}} -->
                            <div v-html="safeRichText(datatitle?.items?.[0]?.content)"></div>
                        </TextsTextSection>
                        <v-autocomplete
                            v-if="show_selected == true && data.length > 0"
                            v-model="data_selected"
                            @update:model-value="(sessionStore.setTransactionFilter(data_selected?.id), refresh++)"
                            no-data-text="No hay registros"
                            :items="data"
                            item-title="descripcion"
                            item-value="id"
                            density="compact"
                            hide-detail
                            return-object
                            label="Seleccione Institución"
                            variant="outlined"
                            menu-icon="mdi:mdi-chevron-down"
                            clear-icon="mdi:mdi-close"
                            :loading="loading"
                            clearable
                        ></v-autocomplete>
                    </v-col>
                    <v-col sm="12">
                        <flow-upload-file :key="refresh" />
                    </v-col>
                </v-row>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>
