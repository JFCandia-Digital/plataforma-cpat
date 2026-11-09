<script setup>
import { getProfilesService } from '~/services/users/getProfiles.service'
import { getInstitutionsService } from '~/services/users/getInstitutions.service'
import { postUsersService } from '~/services/users/postUsers.service'
import { getProfilesAdapter } from '~/adapters/users/getProfiles.adapter'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useSessionStore } from '~/stores/session.store'
import { useAlertsStore } from '~/stores/alerts.store'
import { useAsync } from '~/composables/useAsync'
import { getUserbyIdService } from '~/services/users/getUserbyId.service'

const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()

const router = useRouter()

const formData = ref({})
const profile_id = ref(null)
const profile_list = ref([])
const oae_id = ref(null)
const oaes_list = ref([])

onBeforeMount(() => {
    if (!usePolicie('view_management')) {
        router.push('/auth/access-denied')
        return
    }
    setTimeout(() => {
        getProfiles()
        getOaes()
    }, 500)
})

const setFormData = (name, value) => {
    if (name == 'rut') {
        const [rut, digito_verificador] = value.split('-')
        formData.value.rut = String(rut || '')
            .replace(/\./g, '')
            .replace(/\s/g, '')
        formData.value.digito_verificador = String(digito_verificador || '')
            .trim()
            .slice(-1)
    } else {
        const updateForm = { ...formData.value, [name]: value }
        formData.value = updateForm
    }
    validateForm()
}

const enabledSaveData = ref(false)
const validateForm = () => {
    const { rut, digito_verificador, nombres, apellidos, correo } = formData.value
    if (rut == null || rut == '' || rut.length < 7) return (enabledSaveData.value = false)
    if (digito_verificador == null || digito_verificador == '') return (enabledSaveData.value = false)
    if (nombres == null || nombres == '') return (enabledSaveData.value = false)
    if (apellidos == null || apellidos == '') return (enabledSaveData.value = false)
    if (correo == null || correo == '') return (enabledSaveData.value = false)
    if (profile_id.value == null || profile_id.value == '') return (enabledSaveData.value = false)
    if (oae_id.value == null || oae_id.value == '') return (enabledSaveData.value = false)
    enabledSaveData.value = true
}

const saveData = () => {
    createDataUser()
}

const [loadingCreateUser, callToFetchCreateUser] = useFetchAndLoad()
const createDataUser = () => {
    const fetch = async () =>
        await callToFetchCreateUser(
            postUsersService({
                ...formData.value,
                perfil_id: profile_id.value,
                oae_id: oae_id.value,
            })
        )
    const success = (res) => {
        router.push('/management/userandprofile')
        sessionStore.setRoute('/management/userandprofile')
        alertsStore.setAlert({
            type: 'success',
            text: 'El usuario ha sido creado exitosamente',
        })
    }
    const failed = (err) => {
        if (err?.response && err.response?.data) {
            Object.keys(err.response.data).map((obj) => {
                alertsStore.setAlert({
                    type: 'failed',
                    text: err.response.data[obj],
                })
            })
        } else {
            alertsStore.setAlert({
                type: 'failed',
                text: 'Ha habido un error al crear al usuario',
            })
        }
        throw 'ERROR: No se han podido crear el usuario:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const [loadingGetProfile, callToFetchGetProfile] = useFetchAndLoad()
const getProfiles = () => {
    const fetch = async () => await callToFetchGetProfile(getProfilesService())
    const success = (res) => {
        const data = getProfilesAdapter(res.Items)
        profile_list.value = data.map((obj) => ({
            title: obj.label,
            value: obj.profile_id,
        }))
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener perfiles:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const [loadingGetOaes, callToFetchGetOaes] = useFetchAndLoad()
const getOaes = () => {
    const fetch = async () => await callToFetchGetOaes(getInstitutionsService())
    const success = (res) => {
        const data = res.Items
        oaes_list.value = data.map((obj) => ({
            title: obj.descripcion,
            value: obj.id,
        }))
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener las instituciones:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const [loadingUserData, callToFetchUserData] = useFetchAndLoad()
const getUserData = () => {
    const fetch = async () => await callToFetchUserData(getUserbyIdService(formData.value.rut))
    const success = (res) => {
        formData.value.correo = res?.correo
        formData.value.nombres = res?.nombres
        formData.value.apellidos = res?.apellidos
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener el usuario por rut:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Usuarios y perfiles', 'Nuevo usuario']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row justify="space-between">
                    <v-col sm="12">
                        <v-form>
                            <TextsTitleSection>Crear usuario</TextsTitleSection>
                            <div>
                                <TextsSubtitleSection class="mt-5">Datos personales</TextsSubtitleSection>
                                <v-row class="my-0">
                                    <v-col cols="auto" sm="12" md="6">
                                        <InputsNumberRut
                                            :complete="getUserData"
                                            :name="'rut'"
                                            :label="'Rut'"
                                            :event="setFormData"
                                            :value="null"
                                        ></InputsNumberRut>
                                    </v-col>
                                    <v-col cols="auto" sm="12" md="6">
                                        <InputsEmail
                                            :fetched-value="formData?.correo"
                                            :name="'correo'"
                                            :label="'Correo'"
                                            :event="setFormData"
                                            :value="formData?.correo"
                                        >
                                        </InputsEmail>
                                    </v-col>
                                </v-row>
                                <v-row class="my-0">
                                    <v-col cols="auto" sm="12" md="6">
                                        <InputsText
                                            :fetched-value="formData?.nombres"
                                            :name="'nombres'"
                                            :label="'Nombres'"
                                            :event="(key, value) => setFormData(key, value)"
                                            :value="formData?.nombres"
                                        >
                                        </InputsText>
                                    </v-col>
                                    <v-col cols="auto" sm="12" md="6">
                                        <InputsText
                                            :fetched-value="formData?.apellidos"
                                            :name="'apellidos'"
                                            :label="'Apellidos'"
                                            :event="setFormData"
                                            :value="formData?.apellidos"
                                        >
                                        </InputsText>
                                    </v-col>
                                </v-row>
                                <TextsTextSection class="mt-0 font-weight-black">
                                    Asignación de perfil e institución
                                </TextsTextSection>
                                <v-row class="my-0">
                                    <v-col cols="auto" sm="12" md="6">
                                        <v-select
                                            v-model="profile_id"
                                            class="filter-select"
                                            density="compact"
                                            no-data-text="No hay registros"
                                            hide-detail
                                            @update:modelValue="validateForm"
                                            :items="profile_list"
                                            variant="outlined"
                                            menu-icon="mdi:mdi-chevron-down"
                                            label="Selecciona Perfil"
                                            clearable
                                            clear-icon="mdi:mdi-close"
                                            style="font-weight: 400"
                                        ></v-select>
                                    </v-col>
                                    <v-col cols="auto" sm="12" md="6">
                                        <v-autocomplete
                                            v-model="oae_id"
                                            @update:modelValue="validateForm"
                                            class="filter-select"
                                            :items="oaes_list"
                                            density="compact"
                                            hide-detail
                                            label="Selecciona Institución"
                                            variant="outlined"
                                            no-data-text="No hay registros"
                                            menu-icon="mdi:mdi-chevron-down"
                                            clearable
                                            clear-icon="mdi:mdi-close"
                                        ></v-autocomplete>
                                    </v-col>
                                </v-row>
                                <v-row justify="space-between">
                                    <v-col cols="auto"></v-col>
                                    <v-col cols="auto">
                                        <InputsBtnPrimary v-if="enabledSaveData" :event="saveData">
                                            Crear usuario
                                        </InputsBtnPrimary>
                                        <InputsBtnPrimaryDisabled v-if="!enabledSaveData" :event="saveData">
                                            Crear usuario
                                        </InputsBtnPrimaryDisabled>
                                    </v-col>
                                </v-row>
                            </div>
                        </v-form>
                    </v-col>
                </v-row>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>

<style lang="scss">
@use './settings';

.text .v-label {
    font-weight: 400;
}
</style>
