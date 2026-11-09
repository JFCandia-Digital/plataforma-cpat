<script setup>
import { safeRichText } from '~/helpers/richText'
import RecordsTable from './components/RecordsTable'
import RecordTypes from './components/RecordTypes'
import { useSessionStore } from '~/stores/session.store'
import { useRecordStore } from '~/stores/record.store'
import { useRouter } from '#imports'
import { getRecordsOAE } from '~/services/records/getRecordsOae.service'
// import { getHeader } from '~/services/contents/getHeader.service'

const sessionStore = useSessionStore()
const oaes_list = ref([])
// const Header = ref([])
const oae_id = ref(sessionStore.profile?.oae_id)
const filterOae = ref({
    name: sessionStore.profile.oae,
    value: sessionStore.profile.oae_id,
})
const profile_id = ref(sessionStore.profile?.profile?.profile_id)

const hasParams = ref(false)
const profiles = [1, 7, 6]
const recordStore = useRecordStore()
const router = useRouter()

const { token } = process.client && JSON.parse(sessionStorage.getItem('session'))
const {
    data: datatitle,
    pending,
    error,
    refresh,
} = await useFetch(API_BASE + '/contenidos/ayuda/' + 11, {
    headers: {
        'Content-Type': 'application/json',
        Authorization: 'Bearer ' + token,
        oae: `${sessionStore.profile.oae_id}`,
        rut: `${sessionStore.user.rut}`,
        perfil: `${sessionStore.profile?.profile?.profile_id}`,
    },
})

onMounted(() => {
    // getInfo()
    getOaes()
    const selectedPrevInstitucionId = window.sessionStorage.getItem('oae_filter_record')
    const selectedPrevInstitucion = window.sessionStorage.getItem('oae_filter_record_name')
    //console.log(window.sessionStorage.getItem('oae_filter_record_name'))

    if (selectedPrevInstitucion) {
        filterOae.value.value = selectedPrevInstitucionId
        filterOae.value.name = selectedPrevInstitucion

        //window.sessionStorage.setItem('oae_filter_record_name', '')
        return
    }

    window.sessionStorage.setItem('oae_filter_record', filterOae.value.value)
})

onBeforeMount(() => {
    if (!(usePolicie('view_records') || usePolicie('edit_records')) || blockedByMissingTeam(sessionStore.period))
        router.push('/auth/access-denied')
})

const [loadingGetOaes, callToFetchGetOaes] = useFetchAndLoad()
const getOaes = () => {
    if ([1, 6, 7].includes(Number(profile_id.value))) {
        const fetch = async () => await callToFetchGetOaes(getRecordsOAE())
        const success = (res) => {
            const data = res
            oaes_list.value = data.map((obj) => ({
                name: obj.value,
                value: obj.key,
            }))
        }
        const failed = (err) => {
            throw 'ERROR: No se han podido obtener las instituciones:: ' + err
        }
        useAsync(fetch, success, failed, () => {})
    }
}

// const getInfo = () => {
//     const fetch = async () => await callToFetchGetOaes(getHeader(11))
//     const success = (res) => {
//         if(res && res.items.length > 0){
//             Header.value = res.items[0]
//         }
//     }
//     const failed = (err) => {
//         throw 'ERROR: No se han podido obtener las instituciones:: ' + err
//     }
//     useAsync(fetch, success, failed, () => {})
// }

const createNewRecord = () => {
    if (filterOae.value.value !== oae_id.value && filterOae.value.value !== '*') hasParams.value = true

    recordStore.setInfo({ ...recordStore.info, new_record: true, loading: true })
    let route = {
        path: '/records/type',
    }
    route = hasParams.value ? { ...route, query: { code: filterOae.value.value } } : route
    router.push(route)
}

const updateOaeFilter = () => {
    if (filterOae.value) {
        window.sessionStorage.setItem('oae_filter_record', filterOae.value.value)
        window.sessionStorage.setItem('oae_filter_record_name', filterOae.value.name)
    }
}
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Nómina de procedimientos y tramitaciones']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row justify="space-between">
                    <v-col sm="12">
                        <TextsTitleSection v-show="datatitle?.items?.[0]?.title"
                            >{{ datatitle?.items?.[0]?.title }}
                        </TextsTitleSection>
                        <TextsTextSection v-show="datatitle?.items?.[0]" style="margin: 8px 0px !important">
                            <!-- {{ datatitle.items[0].content }} -->
                            <div v-html="safeRichText(datatitle?.items?.[0]?.content)"></div>
                        </TextsTextSection>
                        <!-- <TextsTitleSection>{{ Header.title }}</TextsTitleSection>
                            <TextsTextSection class="mt-5">{{ Header.content  }}</TextsTextSection> -->
                        <TextsSubtitleSection class="mt-6">¿Cuáles son los tipos de registros?</TextsSubtitleSection>
                        <RecordTypes class="mt-1" />
                        <v-row v-if="profiles.includes(profile_id)" class="my-2">
                            <v-col cols="auto" sm="12">
                                <v-autocomplete
                                    clearable
                                    v-model="filterOae"
                                    :items="oaes_list"
                                    item-title="name"
                                    item-value="value"
                                    density="compact"
                                    hide-detail
                                    return-object
                                    label="Seleccione Institución"
                                    variant="outlined"
                                    menu-icon="mdi:mdi-chevron-down"
                                    clear-icon="mdi:mdi-close"
                                    :loading="loadingGetOaes"
                                    no-data-text="No hay datos disponibles"
                                    @update:modelValue="updateOaeFilter"
                                ></v-autocomplete>
                            </v-col>
                        </v-row>
                        <div
                            class="d-flex justify-center mt-6"
                            v-if="sessionStore.profile.profile.policies.includes('create_records')"
                        >
                            <InputsBtnPrimary
                                v-if="
                                    sessionStore.period?.estado == 'En proceso' ||
                                    sessionStore.period?.estado == 'Habilitado por la DGD' ||
                                    sessionStore.period?.estado == 'Rechazado por la autoridad' ||
                                    sessionStore.profile?.profile?.name == 'administrador'
                                "
                                :event="createNewRecord"
                                icon="gridicons:add-outline"
                                >Crear registro
                            </InputsBtnPrimary>
                            <InputsBtnPrimaryDisabled v-else icon="gridicons:add-outline">
                                Crear registro
                            </InputsBtnPrimaryDisabled>
                        </div>
                        <TextsSubtitleSection class="mt-5">Busca procedimientos administrativos</TextsSubtitleSection>
                        <div class="mt-5">
                            <records-table :filterOae="filterOae?.value" :key="filterOae?.value" />
                        </div>
                    </v-col>
                </v-row>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>
