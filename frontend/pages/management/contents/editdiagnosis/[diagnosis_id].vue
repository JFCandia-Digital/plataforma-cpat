<script setup>
import { QuillEditor } from '@vueup/vue-quill'
import '@vueup/vue-quill/dist/vue-quill.snow.css'
import { useAlertsStore } from '~/stores/alerts.store'
import { getDiagnosisByIdService } from '~/services/contents/getDiagnosisById.service'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useSessionStore } from '~/stores/session.store'
import { useAsync } from '~/composables/useAsync'
import { patchDiagnosisService } from '~/services/contents/patchDiagnosis.service'

const sectionIdContents = ['16', '17', '18']
const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()
const router = useRouter()
const route = useRoute()
const diagnosis_id = ref(route.params?.diagnosis_id)
const is_disabled = ref(false)

const estandar = ref(null)
const recomendacion = ref(null)
const resData = ref({})

const form = reactive({
    id: '',
    label: '',
    estandar: '',
    recomendacion: '',
})

onBeforeMount(() => {
    if (!usePolicie('view_management') || blockedByMissingTeam(sessionStore.period)) router.push('/auth/access-denied')
    setTimeout(() => {
        getData(diagnosis_id.value)
    }, 500)
})

// const validateForm = () => {
//     if (sectionIdContents.includes(diagnosis_id.value)) {
//         enabledSaveData.value = true
//        for (const box of boxes.value) {
//         if (!box.nombre || !box.descripcion || box.descripcion== '\n') {

//             enabledSaveData.value = false;
//             return;
//         }
//     }

//     for (const section of sections.value) {
//         if (!section.descripcion || section.descripcion== '\n') {
//             enabledSaveData.value = false;
//             return;
//         }
//     }

//     } else {
//         if (estandar.value == null || estandar.value == '') return (enabledSaveData.value = false)
//         if (recomendacion.value == null || recomendacion.value == '' || recomendacion.value == '\n') return (enabledSaveData.value = false)
//         enabledSaveData.value = true
//     }
// }

const saveData = () => {
    updateResource()
}

const onEditorReady = (e) => {
    // e.container.querySelector('.ql-blank').innerHTML = body
}

const [loadingCreateUser, callToFetchCreateUser] = useFetchAndLoad()
const updateResource = () => {
    if (form.estandar.length == 0) return

    if (form.recomendacion.length == 0) return

    const body_ = {
        id: form.id,
        label: form.label,
        estandar: form.estandar,
        recomendacion: form.recomendacion,
    }
    const fetch = async () => await callToFetchCreateUser(patchDiagnosisService(body_))
    const success = (res) => {
        sessionStore.setContent('five')
        router.push('/management/contents')
        alertsStore.setAlert({
            type: 'success',
            text: 'Instrucción editada exitosamente',
        })
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido crear el recurso:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const getData = (id_) => {
    const fetch = async () => await callToFetchCreateUser(getDiagnosisByIdService(id_))
    const success = (res) => {
        form.id = res.data[0].id
        form.label = res.data[0].label
        form.estandar = res.data[0].estandar
        form.recomendacion = res.data[0].recomendacion
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido crear el recurso:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const discard = () => {
    sessionStore.setContent('five')
    router.push('/management/contents')
}
</script>

<template>
    <template v-if="!sectionIdContents.includes(diagnosis_id)">
        <v-container fluid class="pa-0">
            <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Contenidos', 'Diagnostico']" />
            <CardsSection>
                <TransitionsSlideX>
                    <v-row justify="space-between">
                        <v-col sm="12">
                            <v-form>
                                <TextsTitleSection>Editar enunciado</TextsTitleSection>
                                <div>
                                    <v-row class="my-2">
                                        <v-col cols="auto" sm="12" md="12">
                                            <v-text-field
                                                class="text"
                                                label="Estandar"
                                                variant="outlined"
                                                :density="
                                                    !sessionStore.size
                                                        ? 'compact'
                                                        : sessionStore.size == 2
                                                          ? 'comfortable'
                                                          : 'default'
                                                "
                                                v-model="form.estandar"
                                                clear-icon="mdi:mdi-close"
                                                hide-details
                                            ></v-text-field>
                                            <span class="text-red mt-2 text-caption" v-if="form.estandar.length == 0"
                                                >Campo requerido</span
                                            >
                                        </v-col>
                                    </v-row>

                                    <v-row class="mb-1 mt-5">
                                        <v-col cols="auto" sm="12" md="12">
                                            <v-textarea
                                                variant="outlined"
                                                label="Recomendación"
                                                :density="
                                                    !sessionStore.size
                                                        ? 'compact'
                                                        : sessionStore.size == 2
                                                          ? 'comfortable'
                                                          : 'default'
                                                "
                                                auto-grow
                                                v-model="form.recomendacion"
                                                maxlength="3000"
                                                @keydown="countCharacters"
                                            />
                                            <span class="text-red mt-0 text-caption" v-if="form.recomendacion.length == 0"
                                                >Campo requerido</span
                                            >
                                            <p class="text-right">
                                                <span>{{ form.recomendacion.length }}/3000</span>
                                            </p>
                                        </v-col>
                                    </v-row>

                                    <v-row justify="end">
                                        <v-col cols="auto" style="display: flex; gap: 8px; margin: 24px 0px 0px 0px">
                                            <InputsBtnSecondary :event="discard"> Descartar </InputsBtnSecondary>
                                            <InputsBtnPrimary :event="saveData" :disabled="is_disabled">
                                                Guardar cambios
                                            </InputsBtnPrimary>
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
</template>

<style lang="scss">
@use './settings';

.ql-container {
    min-height: 150px;
    height: auto;
}

.ql-editor {
    min-height: 150px;
    height: auto;
}

.box-upload {
    display: flex;
    flex-direction: column;
    row-gap: 2;
    column-gap: 5px;
    padding: 10px 5px;
    width: 100%;
    height: 120px;
    border: 1px solid #ccc;
    border-radius: 10px;
    background-color: var(--bgSecondary);
    justify-content: space-evenly;
    margin-top: 34px;
    margin-bottom: 34px;
}

.box-dashed {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    border: 1px dashed #00135a;
    border-radius: 10px;
    width: 100%;
    height: 150px;
    background: var(--softPrimary);
    margin-top: 24px;
    margin-bottom: 24px;
    padding: 24px;
}

.v-selection-control--dirty {
    i {
        color: var(--primary);
    }
}
</style>
