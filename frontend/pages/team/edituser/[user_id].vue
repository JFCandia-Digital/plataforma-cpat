<script setup>
import UserPersonalFields from '~/components/management/UserPersonalFields.vue'
import UserAssignmentFields from '~/components/management/UserAssignmentFields.vue'
import { useUserFormOptions } from '~/composables/useUserFormOptions'
import { showApiErrors } from '~/utils/apiErrorMessages'
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'
import { getUserbyIdService } from '~/services/users/getUserbyId.service'
import { putUsersService } from '~/services/users/putUsers.service'
import { patchProfileService } from '~/services/users/patchProfile.service'
import { deleteUsersService } from '~/services/users/deleteUsers.service'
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
const oae_id = ref(null)
const { profile_list, oaes_list, loadingGetOaes, getProfiles, getOaes } = useUserFormOptions({
    allowedProfileIds: [3, 4, 8],
    onOaesLoaded: () => (oae_id.value = sessionStore.profile.oae_id),
})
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

    if (rutLogued === Number.parseInt(user_id.value) && profileLogued == 'coordinador_de_transformacion_digital') {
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
        showApiErrors(alertsStore, err, 'No se han podido editar el usuario')
        throw new Error('ERROR: No se han podido editar el usuario:: ' + err)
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
        throw new Error('ERROR: No se ha podido asignar el perfil al usuario:: ' + err)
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
        showApiErrors(alertsStore, err, 'No se han podido obtener el usuario por rut')
        throw new Error('ERROR: No se han podido obtener el usuario por rut:: ' + err)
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
                                <UserPersonalFields
                                    :formData="formData"
                                    :setFormData="setFormData"
                                    :emailDisabled="!sessionStore.profile.profile.policies.includes('edit_team') || cannotEdit"
                                    :namesDisabled="sessionStore.profile.profile.policies.includes('edit_team') && !cannotEdit"
                                />

                                <TextsSubtitleSection class="mt-0">Asignación de perfil e institución</TextsSubtitleSection>
                                <UserAssignmentFields
                                    v-model:profileId="profile_id"
                                    v-model:oaeId="oae_id"
                                    :profileList="profile_list"
                                    :oaesList="oaes_list"
                                    :profileDisabled="!sessionStore.profile.profile.policies.includes('edit_team') || cannotEdit"
                                    oaeDisabled
                                    :oaeLoading="loadingGetOaes"
                                />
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
