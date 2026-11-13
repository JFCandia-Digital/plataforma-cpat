<script setup>
import { useSessionStore } from '~/stores/session.store'
import { useRouter } from '#imports'

/** services */
import { getUserInfoService } from '~~/services/auth/auth.service'

/** composables */
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'

/** components */
import ProfileSelect from './components/ProfileSelect.vue'

const [_, callToFetch] = useFetchAndLoad()
const sessionStore = useSessionStore()
const router = useRouter()

/** varibles reactivas */
const loading = ref(null)
const formData = ref({})

onMounted(async () => {
    sessionStore.setRoute('/auth/profile')
    loading.value = true
    if (sessionStore.refresh) {
        await getUserInfo()
    }
    window.sessionStorage.removeItem('oae_filter_record')
    window.sessionStorage.removeItem('oae_filter_record_name')
})

const getUserInfo = async () => {
    const fetch = async () => await callToFetch(getUserInfoService(sessionStore.user.rut))
    const success = (data) => {
        // console.log(sessionStore.profile)
        // console.log('getUserInfo')
        sessionStore.setSession(sessionStore.userInfoFormatted(data, sessionStore.profile))
    }
    const failed = (error) => {
        throw new Error('ERROR: No se ha podido obtener información de usuario:: ' + error)
    }
    useAsync(fetch, success, failed, () => {})
}

const setOae = (name, value) => {
    const oae = sessionStore.profiles.find((obj) => obj.oae == value)
    formData.value = !!oae ? { ...oae } : {}
}

const setProfile = async (item) => {
    // console.log('setProfile')
    sessionStore.setProfile({
        oae_id: formData.value.oae_id,
        oae: formData.value.oae,
        profile: {
            profile_id: item.profile_id,
            name: item.name,
            label: item.label,
            policies: item.policies,
            is_first_login: item.is_first_login,
        },
    })

    // sessionStore.setRoute('/home')
    // router.push('/home')
    //setTimeout(() => router.push('/home'), 300)
}

watch(
    () => sessionStore.profile,
    (val) => {
        if (val.profile && val.profile.profile_id) {
            router.push('/home')
        }
        //if (val) router.push('/home')
        //if (val) router.push('/home')
    }
)
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Seleccion de perfil']" />
        <v-card v-if="loading" class="pa-6">
            <v-row class="pa-0 ma-0">
                <v-col class="py-0" sm="12" md="4">
                    <TextsTitleSection
                        >{{ 'Hola ' + sessionStore.user.name + ' ' + sessionStore.user.last_name }}
                    </TextsTitleSection>
                    <TextsTextSection class="mt-2 mb-3"> ¿Con que institución deseas ingresar hoy? </TextsTextSection>
                    <profile-select
                        :name="'oae'"
                        :event="setOae"
                        :label="'Selecciona institución a revisar'"
                        :items="sessionStore.profiles.map((oae) => oae.oae)"
                    />
                </v-col>
            </v-row>

            <v-row v-if="formData?.profiles?.length" class="pb-0 ma-0">
                <v-col sm="12" class="py-0">
                    <TextsTextSection class="mt-0"> ¿Con cual será el perfil que deseas ingresar? </TextsTextSection>
                </v-col>

                <v-col v-for="(item, index) of formData?.profiles" :key="index" cols="12" sm="12" md="6" lg="4">
                    <v-card
                        class="px-4 py-4 w-100 h-100"
                        style="display: flex; flex-direction: column"
                        variant="outlined"
                        color="c_primary"
                    >
                        <v-card-title
                            class="pa-0"
                            :style="
                                'font-size: ' +
                                (sessionStore.size + 18) +
                                'px; font-weight: 500; height:auto;white-space: pre-wrap; hyphens: initial;line-height:24px'
                            "
                        >
                            {{ item.label }}
                        </v-card-title>
                        <v-card-text
                            class="pa-0"
                            :style="
                                'font-size: ' +
                                (sessionStore.size + 14) +
                                'px; font-weight: 400; height:auto;white-space: pre-wrap; hyphens: initial;line-height:24px'
                            "
                        >
                            <!-- Lo que puede hacer con este perfil -->
                        </v-card-text>
                        <v-card-actions style="height: 50px; position: relative; bottom: 0px; padding: 0px">
                            <InputsBtnPrimary class="my-2" :event="() => setProfile(item)">Acceder</InputsBtnPrimary>
                        </v-card-actions>
                    </v-card>
                </v-col>
            </v-row>
        </v-card>
    </v-container>
</template>

<style lang="scss" scoped></style>
