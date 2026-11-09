<script setup>
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'
import { getUserbyIdService } from '~/services/users/getUserbyId.service'
import { getProfilesService } from '~/services/users/getProfiles.service'
import { getInstitutionsService } from '~/services/users/getInstitutions.service'
import { putUsersService } from '~/services/users/putUsers.service'
import { patchProfileService } from '~/services/users/patchProfile.service'
import { deleteUsersService } from '~/services/users/deleteUsers.service'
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
const cannotEdit = ref(false)

onBeforeMount(() => {
    if (!usePolicie('view_team')) {
        router.push('/auth/access-denied')
        return
    }
    setTimeout(() => {
        getDataUser()
        getProfiles()
        getOaes()
    }, 500)
})

onMounted(() => {
    const profileLogued = sessionStore.currentProfile.name
    const rutLogued = sessionStore.currentUser.rut

    if (rutLogued === parseInt(user_id.value) && profileLogued == 'coordinador_de_transformacion_digital') {
        cannotEdit.value = true
    }
})

const setFormData = (name, value) => {
    formData.value[name] = value
    formData.value.estado = true
}

const saveData = () => {
    if (formData.value.estado) putDataUser()
    if (profile_id.value && oae_id.value) changeUserProfile()
}

const [loadingPutUser, callToFetchPutUser] = useFetchAndLoad()
const putDataUser = () => {
    const fetch = async () => await callToFetchPutUser(putUsersService(formData.value, user_id.value))
    const success = (res) => {
        router.push('/team')
        sessionStore.setRoute('/team')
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
                text: 'No se han podido editar el usuario',
            })
        }
        throw 'ERROR: No se han podido editar el usuario:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const [loadingCreateUser, callToFetchCreateUser] = useFetchAndLoad()
const changeUserProfile = () => {
    const fetch = async () =>
        await callToFetchCreateUser(patchProfileService(perfil.value.perfiles[0].perfil_id, profile_id.value, user_id.value))
    const success = (res) => {
        // router.push('/team')
        // sessionStore.setRoute('/team')
        // alertsStore.setAlert({
        //     type: 'success',
        //     text: 'Se ha asignado un nuevo perfil al usuario exitosamente',
        // })
        // getDataUser()
    }
    const failed = (err) => {
        // if (err?.response && err.response?.data) {
        //     Object.keys(err.response.data).map((obj) => {
        //         alertsStore.setAlert({
        //             type: 'failed',
        //             text: err.response.data[obj],
        //         })
        //     })
        // } else {
        //     alertsStore.setAlert({
        //         type: 'failed',
        //         text: 'No se ha podido asignar el perfil al usuario',
        //     })
        // }
        throw 'ERROR: No se ha podido asignar el perfil al usuario:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const perfil = ref({})
const [loadingGetUser, callToFetchGetUser] = useFetchAndLoad()
const getDataUser = () => {
    const fetch = async () => await callToFetchGetUser(getUserbyIdService(user_id.value))
    const success = (res) => {
        let show = false
        let oaes = res.roles
        for (let o in oaes) {
            if (oaes[o].oae_id == sessionStore.profile.oae_id) {
                show = true
            }
        }

        if (!show) {
            alertsStore.setAlert({
                type: 'failed',
                text: 'No se han podido obtener el usuario por rut',
            })
            return
        }

        formData.value = res
        perfil.value = res.roles.find((obj) => obj.oae_id == sessionStore.profile.oae_id)

        // console.log(perfil.value)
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
                text: 'No se han podido obtener el usuario por rut',
            })
        }
        throw 'ERROR: No se han podido obtener el usuario por rut:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const [loadingGetProfile, callToFetchGetProfile] = useFetchAndLoad()
const getProfiles = () => {
    const fetch = async () => await callToFetchGetProfile(getProfilesService())
    const success = (res) => {
        const data = getProfilesAdapter(res.Items)
        profile_list.value = data
            .map((obj) => ({ title: obj.label, value: obj.profile_id }))
            .filter((obj) => obj.value == 3 || obj.value == 4 || obj.value == 8)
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
                text: 'No se han podido obtener perfiles',
            })
        }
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
        oae_id.value = sessionStore.profile.oae_id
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
                text: 'No se han podido obtener las instituciones',
            })
        }
        throw 'ERROR: No se han podido obtener las instituciones:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Equipo de trabajo', 'Editar usuario']" />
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
                                            :disabled="!sessionStore.profile.profile.policies.includes('edit_team') || cannotEdit"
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
                                            :disabled="sessionStore.profile.profile.policies.includes('edit_team') && !cannotEdit"
                                        ></InputsText>
                                    </v-col>
                                    <v-col cols="auto" sm="12" md="6">
                                        <InputsText
                                            :name="'apellidos'"
                                            :label="'Apellidos'"
                                            :event="setFormData"
                                            :value="formData?.apellidos"
                                            :disabled="sessionStore.profile.profile.policies.includes('edit_team') && !cannotEdit"
                                        ></InputsText>
                                    </v-col>
                                </v-row>

                                <TextsSubtitleSection class="mt-0">Asignación de perfil e institución</TextsSubtitleSection>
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
                                            :disabled="!sessionStore.profile.profile.policies.includes('edit_team') || cannotEdit"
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
                                            disabled
                                            clearable
                                            clear-icon="mdi:mdi-close"
                                            :loading="loadingGetOaes"
                                            no-data-text="No hay registros"
                                        ></v-autocomplete>
                                    </v-col>
                                </v-row>
                                <v-row
                                    justify="space-between"
                                    v-if="sessionStore.profile.profile.policies.includes('edit_team') && !cannotEdit"
                                >
                                    <v-col cols="auto"></v-col>
                                    <v-col cols="auto">
                                        <InputsBtnPrimary :event="saveData">Guardar cambios</InputsBtnPrimary>
                                    </v-col>
                                </v-row>
                            </div>
                        </v-form>
                        <v-row v-if="Object.keys(formData).length">
                            <v-col>
                                <TextsTitleSection class="mt-6 mb-2">Perfiles asignados al usuario</TextsTitleSection>
                                <ProfileTable />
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
