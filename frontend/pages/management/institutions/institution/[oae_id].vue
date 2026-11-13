<script setup>
import { VSkeletonLoader } from 'vuetify/labs/VSkeletonLoader'
import { getInstitutionbyIdService } from '~/services/users/getInstitutionbyId.service'
import { putInstitutionsService } from '~/services/users/putInstitutions.service'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { useRouter } from '#imports'
import { useAlertsStore } from '~/stores/alerts.store'
import { useSessionStore } from '~/stores/session.store'

const sessionStore = useSessionStore()
const route = useRoute()
const router = useRouter()
const alertsStore = useAlertsStore()
const oae_id = ref(route.params?.oae_id)

const oaeData = ref({})
const is_part = ref(null)

onMounted(() => {
    setTimeout(() => getData(), 500)
})

const [loading, callToFetch] = useFetchAndLoad()

onBeforeMount(() => {
    if (!usePolicie('view_management') || blockedByMissingTeam(sessionStore.period)) router.push('/auth/access-denied')
})

const getData = () => {
    const fetch = async () => await callToFetch(getInstitutionbyIdService(oae_id))
    const success = (res) => {
        oaeData.value = res
        if (res.indicador_transformacion_digital !== null) {
            is_part.value = res.indicador_transformacion_digital ? 'true' : ''
        } else {
            is_part.value = ''
        }
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido obtener institución por id:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const backPage = () => {
    router.push('/management/institutions')
}

const setFormData = (name, value) => {
    oaeData.value[name] = value
}

const saveInstitution = () => {
    const descripcion = String(oaeData.value.descripcion || '').trim()
    if (!descripcion) {
        alertsStore.setAlert({
            type: 'failed',
            text: 'El nombre de la institución es obligatorio.',
        })
        return
    }
    const body = {
        descripcion,
        indicador_transformacion_digital: is_part.value === 'true',
    }
    const fetch = async () => await callToFetch(putInstitutionsService(oae_id, body))
    const success = (res) => {
        router.push('/management/institutions')
        alertsStore.setAlert({
            type: 'success',
            text: 'Institución modificada exitosamente',
        })
    }
    const failed = (err) => {
        alertsStore.setAlert({
            type: 'failed',
            text: 'Error al modificar la institución',
        })
        throw new Error('ERROR: No se han podido guardar institución:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Registro de instituciones', 'Detalle de instituciones']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row justify="space-between">
                    <v-col sm="12" class="ma-0">
                        <v-form>
                            <TextsTitleSection>Registro de instituciones</TextsTitleSection>
                            <TextsTextSection class="mt-5 ma-0"
                                >Morem ipsum dolor sit amet, consectetur adipiscing elit. Nunc vulputate libero et velit interdum,
                                ac aliquet odio mattis.Morem ipsum dolor sit amet, consectetur adipiscing elit. Nunc vulputate
                                libero et velit interdum, ac aliquet odio mattis.Morem ipsum dolor sit amet, consectetur
                                adipiscing elit. Nunc vulputate libero et velit interdum, ac aliquet odio mattis.
                                <div v-if="Object.keys(oaeData).length">
                                    <TextsTextSection class="mt-6" aria-label="Código de la institución">
                                        Código de la institución:
                                    </TextsTextSection>

                                    <TextsTextSection class="font-weight-black">
                                        {{ oaeData?.codigo }}
                                    </TextsTextSection>

                                    <v-row class="mt-5">
                                        <v-col cols="auto" sm="12">
                                            <InputsText
                                                label="Nombre de Ministerio"
                                                :value="oaeData?.padre_descripcion"
                                                :disabled="false"
                                            ></InputsText>
                                        </v-col>
                                    </v-row>
                                    <v-row class="mt-2">
                                        <v-col cols="auto" sm="12">
                                            <InputsText
                                                label="Nombre de la Intitución"
                                                :value="oaeData?.descripcion"
                                                :name="'descripcion'"
                                                :event="setFormData"
                                                :enabled="true"
                                            ></InputsText>
                                        </v-col>
                                    </v-row>
                                    <v-row class="mt-2">
                                        <v-col cols="auto" sm="12">
                                            <InputsText
                                                label="Siglas de la institución"
                                                :value="oaeData?.sigla || '--'"
                                                :disabled="false"
                                            ></InputsText>
                                        </v-col>
                                    </v-row>
                                    <TextsTextSection class="font-weight-black"
                                        >¿Es parte del indicador de transformación digital?</TextsTextSection
                                    >

                                    <v-radio-group v-model="is_part" inline>
                                        <v-radio class="font-weight-black" label="Si" value="true" :color="'c_primary'"></v-radio>
                                        <v-radio class="font-weight-black" label="No" value="" :color="'c_primary'"></v-radio>
                                    </v-radio-group>
                                </div>
                                <div class="mt-5 mx-0 px-0" v-if="!Object.keys(oaeData).length">
                                    <v-skeleton-loader type="article"></v-skeleton-loader>
                                </div>
                            </TextsTextSection>
                            <v-row justify="end" class="mx-0 mt-4 mb-3" style="display: flex; gap: 16px">
                                <InputsBtnSecondary :icon="'material-symbols:arrow-back'" :event="backPage">
                                    Regresar
                                </InputsBtnSecondary>
                                <InputsBtnPrimary :icon="'material-symbols:save-outline'" :event="saveInstitution">
                                    Guardar
                                </InputsBtnPrimary>
                            </v-row>
                        </v-form>
                    </v-col>
                </v-row>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>

<style lang="scss">
@use './settings';

.v-selection-control .v-label {
    padding-left: 1px;
}

.v-selection-control {
    margin-right: 20px;
}
</style>
