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
const email = ref(null)
const name = ref(null)
const lastname = ref(null)
const profile_list = ref([])
const oae_id = ref(null)
const oaes_list = ref([])
const teamCount = ref(sessionStore.period?.teamCount)

onBeforeMount(() => {
    if (!usePolicie('view_team')) {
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
        formData.value.rut = String(value.split('-')[0] || '')
            .replace(/\./g, '')
            .replace(/\s/g, '')
        formData.value.digito_verificador = String(value.split('-')[1] || '')
            .trim()
            .slice(-1)
    } else {
        formData.value[name] = value
    }
    validateForm()
}

const enabledSaveData = ref(false)
const validateForm = () => {
    const { rut, digito_verificador, nombres, apellidos, correo } = formData.value
    if (rut == null || rut == '' || rut.length < 7) return (enabledSaveData.value = false)
    if (digito_verificador == null || digito_verificador == '') return (enabledSaveData.value = false)
    if (name.value == null || name.value == '') return (enabledSaveData.value = false)
    if (lastname.value == null || lastname.value == '') return (enabledSaveData.value = false)
    if (!/^\S+@\S+\.\S+$/.test(email.value)) return (enabledSaveData.value = false)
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
                apellidos: lastname.value,
                nombres: name.value,
                correo: email.value,
                perfil_id: profile_id.value,
                oae_id: oae_id.value,
            })
        )
    const success = (res) => {
        router.push('/team')
        sessionStore.setRoute('/team')
        sessionStore.setProfile({
            ...sessionStore.profile,
            profile: { ...sessionStore.profile.profile, is_first_login: false },
        })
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

const isFoundUser = ref(false)
const [loadingUserData, callToFetchUserData] = useFetchAndLoad()
const getUserData = () => {
    const fetch = async () => await callToFetchUserData(getUserbyIdService(formData.value.rut))
    const success = (res) => {
        formData.value.correo = res?.correo
        email.value = res?.correo
        formData.value.nombres = res?.nombres
        name.value = res?.nombres
        formData.value.apellidos = res?.apellidos
        lastname.value = res?.apellidos
        isFoundUser.value = true
    }
    const failed = (err) => {
        isFoundUser.value = false
        throw 'ERROR: No se han podido obtener el usuario por rut:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const Validatecorreo = (correo) => {
    if (!/^\S+@\S+\.\S+$/.test(correo)) {
        return ['El correo electrónico ingresado no es válido']
    } else return []
}
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Equipo de trabajo', 'Nuevo usuario']" />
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
                                    <v-col cols="auto" sm="12" md="6" :key="isFoundUser ? formData?.correo : 1">
                                        <v-text-field
                                            :name="'correo'"
                                            :label="'correo'"
                                            variant="outlined"
                                            :density="'compact'"
                                            :value="email"
                                            v-model="email"
                                            @update:model-value="
                                                (newValue) => {
                                                    email = newValue
                                                    validateForm()
                                                }
                                            "
                                            :rules="Validatecorreo(email)"
                                        ></v-text-field>
                                    </v-col>
                                </v-row>
                                <v-row class="my-0">
                                    <v-col cols="auto" sm="12" md="6" :key="isFoundUser ? formData?.nombres : 2">
                                        <v-text-field
                                            :name="'nombres'"
                                            :label="'Nombres'"
                                            variant="outlined"
                                            :density="'compact'"
                                            :value="name"
                                            v-model="name"
                                            @update:model-value="
                                                (newValue) => {
                                                    name = newValue
                                                    validateForm()
                                                }
                                            "
                                        ></v-text-field>
                                    </v-col>
                                    <v-col cols="auto" sm="12" md="6" :key="isFoundUser ? formData?.apellidos : 3">
                                        <v-text-field
                                            :name="'apellidos'"
                                            :label="'apellidos'"
                                            variant="outlined"
                                            :density="'compact'"
                                            :value="lastname"
                                            v-model="lastname"
                                            @update:model-value="
                                                (newValue) => {
                                                    lastname = newValue
                                                    validateForm()
                                                }
                                            "
                                        ></v-text-field>
                                    </v-col>
                                </v-row>
                                <TextsSubtitleSection class="mt-0"> Asignación de perfil e institución </TextsSubtitleSection>
                                <v-row class="my-0">
                                    <v-col cols="auto" sm="12" md="6">
                                        <v-select
                                            v-model="profile_id"
                                            class="filter-select"
                                            density="compact"
                                            hide-detail
                                            @update:modelValue="validateForm"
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
                                            @update:modelValue="validateForm"
                                            class="filter-select"
                                            :items="oaes_list"
                                            density="compact"
                                            hide-detail
                                            label="Selecciona Institución"
                                            variant="outlined"
                                            menu-icon="mdi:mdi-chevron-down"
                                            clearable
                                            clear-icon="mdi:mdi-close"
                                            disabled
                                            :loading="loadingGetOaes"
                                            no-data-text="No hay registros"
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
