<script setup>
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'
import { getUserbyIdService } from '~/services/users/getUserbyId.service'
import { getProfilesService } from '~/services/users/getProfiles.service'
import { getInstitutionsService } from '~/services/users/getInstitutions.service'
import { putUsersService } from '~/services/users/putUsers.service'
import { getProfilesAdapter } from '~/adapters/users/getProfiles.adapter'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useSessionStore } from '~/stores/session.store'
import { useAsync } from '~/composables/useAsync'
import ProfileTable from './components/ProfileTable'
import { useAlertsStore } from '~/stores/alerts.store'

const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()

const route = useRoute()
const router = useRouter()
const user_id = ref(route.params?.user_id)

const formData = ref({})
const profile_id = ref(null)
const profile_list = ref([])
const oae_id = ref(null)
const oaes_list = ref([])
const isEditUser = ref(false)

const newProfile = ref(null)

onBeforeMount(() => {
    if (!usePolicie('view_management')) {
        router.push('/auth/access-denied')
        return
    }
    setTimeout(() => {
        getDataUser()
        getProfiles()
        getOaes()
    }, 500)
})

const setFormData = (name, value) => {
    formData.value[name] = value
    formData.value.estado = true
    isEditUser.value = true
}

const clearNewProfile = () => {
    newProfile.value = null
    profile_id.value = null
    oae_id.value = null
}

const saveDataProfile = () => {
    if (profile_id.value && oae_id.value) {
        const profile_item = profile_list.value.find((obj) => obj.value == profile_id.value)
        const oae_item = oaes_list.value.find((obj) => obj.value == oae_id.value)
        newProfile.value = {
            perfil: profile_item.title,
            profile_id: profile_item.value,
            oae: oae_item.title,
            oae_id: oae_item.value,
        }
    }
}

const [loadingPutUser, callToFetchPutUser] = useFetchAndLoad()
const putDataUser = () => {
    const fetch = async () => await callToFetchPutUser(putUsersService(formData.value, user_id.value))
    const success = (res) => {
        router.push('/management/userandprofile')
        sessionStore.setRoute('/management/userandprofile')
        alertsStore.setAlert({
            type: 'success',
            text: 'El usuario se ha actualizado exitosamente',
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
                text: 'Ha habido un error al actualizar al usuario',
            })
        }
        throw 'ERROR: No se han podido editar el usuario:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const [loadingGetUser, callToFetchGetUser] = useFetchAndLoad()
const getDataUser = () => {
    const fetch = async () => await callToFetchGetUser(getUserbyIdService(user_id.value))
    const success = (res) => {
        const firstRole = (res.roles || [])[0] || {}
        const firstPerfil = (firstRole.perfiles || [])[0] || {}
        const perfilId = res.perfil_id ?? res.profile_id ?? firstPerfil.perfil_id ?? firstPerfil.profile_id
        formData.value = {
            ...res,
            perfil_id: perfilId,
            estado: res.estado !== false,
        }
        profile_id.value = perfilId
        oae_id.value = res.oae_id ?? firstRole.oae_id
    }
    const failed = (err) => {
        throw 'ERROR: No se han podido obtener el usuario por rut:: ' + err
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
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Usuarios y perfiles', 'Editar usuario']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row justify="space-between">
                    <v-col sm="12">
                        <v-form>
                            <TextsTitleSection>Editar usuario</TextsTitleSection>
                            <div v-if="Object.keys(formData).length">
                                <TextsSubtitleSection class="mt-5">Datos personales</TextsSubtitleSection>
                                <v-row class="my-0">
                                    <v-col cols="auto" sm="12" md="6">
                                        <InputsText
                                            :name="'rut'"
                                            :label="'Rut'"
                                            :event="setFormData"
                                            :value="`${formData?.rut} - ${formData?.digito_verificador}`"
                                            :disabled="false"
                                        ></InputsText>
                                    </v-col>
                                    <v-col cols="auto" sm="12" md="6">
                                        <InputsEmail
                                            :name="'correo'"
                                            :label="'Correo'"
                                            :event="setFormData"
                                            :value="formData?.correo"
                                        ></InputsEmail>
                                    </v-col>
                                </v-row>
                                <v-row class="my-0">
                                    <v-col cols="auto" sm="12" md="6">
                                        <InputsText
                                            :name="'nombres'"
                                            :label="'Nombres'"
                                            :event="setFormData"
                                            :value="formData?.nombres"
                                        ></InputsText>
                                    </v-col>
                                    <v-col cols="auto" sm="12" md="6">
                                        <InputsText
                                            :name="'apellidos'"
                                            :label="'Apellidos'"
                                            :event="setFormData"
                                            :value="formData?.apellidos"
                                        ></InputsText>
                                    </v-col>
                                </v-row>
                                <v-row justify="space-between" class="my-0">
                                    <v-col cols="auto" class="my-0"></v-col>
                                    <v-col cols="auto" class="my-0 py-0">
                                        <InputsBtnPrimary v-show="isEditUser" :event="putDataUser">
                                            Guardar usuario
                                        </InputsBtnPrimary>
                                        <InputsBtnPrimaryDisabled v-show="!isEditUser">Guardar usuario</InputsBtnPrimaryDisabled>
                                    </v-col>
                                </v-row>
                                <v-divider class="mt-10"></v-divider>
                                <TextsSubtitleSection class="mt-4">Asignación de perfil e institución</TextsSubtitleSection>
                                <v-row class="my-0">
                                    <v-col cols="auto" sm="12" md="6">
                                        <v-select
                                            v-model="profile_id"
                                            class="filter-select"
                                            density="compact"
                                            hide-detail
                                            :items="profile_list"
                                            variant="outlined"
                                            menu-icon="mdi:mdi-chevron-down"
                                            label="Selecciona Perfil"
                                            clearable
                                            clear-icon="mdi:mdi-close"
                                            no-data-text="No hay registros"
                                        ></v-select>
                                    </v-col>
                                    <v-col cols="auto" sm="12" md="6">
                                        <v-autocomplete
                                            v-model="oae_id"
                                            class="filter-select"
                                            :items="oaes_list"
                                            density="compact"
                                            hide-detail
                                            label="Selecciona Institución"
                                            variant="outlined"
                                            menu-icon="mdi:mdi-chevron-down"
                                            clearable
                                            clear-icon="mdi:mdi-close"
                                            no-data-text="No hay registros"
                                        ></v-autocomplete>
                                    </v-col>
                                </v-row>
                                <v-row justify="space-between" class="my-0">
                                    <v-col cols="auto"></v-col>
                                    <v-col cols="auto" class="my-0 py-0">
                                        <InputsBtnPrimary v-show="!newProfile" :event="saveDataProfile">
                                            Agregar perfil
                                        </InputsBtnPrimary>
                                        <InputsBtnPrimaryDisabled v-show="newProfile">Agregar perfil</InputsBtnPrimaryDisabled>
                                    </v-col>
                                </v-row>
                            </div>
                        </v-form>
                        <v-row v-if="Object.keys(formData).length">
                            <v-col>
                                <TextsTitleSection class="mt-10 mb-2">Perfiles asignados al usuario</TextsTitleSection>
                                <ProfileTable
                                    :clearNewProfile="clearNewProfile"
                                    :formData="formData"
                                    :key="newProfile"
                                    :newProfile="newProfile"
                                />
                            </v-col>
                        </v-row>
                        <v-row v-if="!Object.keys(formData).length">
                            <v-col>
                                <v-skeleton-loader class="mt-5" type="article"></v-skeleton-loader>
                            </v-col>
                        </v-row>
                    </v-col>
                </v-row>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>
