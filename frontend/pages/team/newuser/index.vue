<script setup>
import { useUserFormOptions } from '~/composables/useUserFormOptions'
import { showApiErrors } from '~/utils/apiErrorMessages'
import { postUsersService } from '~/services/users/postUsers.service'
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
const oae_id = ref(null)
const { profile_list, oaes_list, loadingGetOaes, getProfiles, getOaes } = useUserFormOptions({
    allowedProfileIds: [3, 4, 8],
    onOaesLoaded: () => (oae_id.value = sessionStore.profile.oae_id),
})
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
            .replaceAll('.', '')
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
const isFormValid = () => {
    const { rut, digito_verificador } = formData.value
    if (rut == null || rut == '' || rut.length < 7) return false
    if (digito_verificador == null || digito_verificador == '') return false
    if (name.value == null || name.value == '') return false
    if (lastname.value == null || lastname.value == '') return false
    if (!/^[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+$/.test(email.value)) return false
    if (profile_id.value == null || profile_id.value == '') return false
    if (oae_id.value == null || oae_id.value == '') return false
    return true
}

const validateForm = () => {
    enabledSaveData.value = isFormValid()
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
        showApiErrors(alertsStore, err, 'Ha habido un error al crear al usuario')
        throw new Error('ERROR: No se han podido crear el usuario:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const isFoundUser = ref(false)
// Usuario de otra institución: el GET no entrega su correo, se ingresa y queda guardado en su cuenta
const isEmailHidden = ref(false)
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
        isEmailHidden.value = !res?.correo
    }
    const failed = (err) => {
        isFoundUser.value = false
        isEmailHidden.value = false
        throw new Error('ERROR: No se han podido obtener el usuario por rut:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const Validatecorreo = (correo) => {
    if (!/^[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+$/.test(correo)) {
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
                                            :hint="
                                                isEmailHidden
                                                    ? 'Este usuario ya existe en otra institución. Ingresa su correo: se guardará en su cuenta.'
                                                    : ''
                                            "
                                            :persistent-hint="isEmailHidden"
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
