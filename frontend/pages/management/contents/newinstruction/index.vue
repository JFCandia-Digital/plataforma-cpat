<script setup>
import { QuillEditor } from '@vueup/vue-quill'
import '@vueup/vue-quill/dist/vue-quill.snow.css'
import { postInstructionsService } from '~/services/contents/postInstructions.service'
import { getResourceUploadService, uploadFileService } from '~/services/contents/getResourceUpload.service'
import { useAlertsStore } from '~/stores/alerts.store'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'

import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'
const alertsStore = useAlertsStore()
const sessionStore = useSessionStore()
const router = useRouter()
const formData = ref({})
const body = ref(null)
const fileInput = ref(null)
const archiveData = ref(null)

const state = reactive({
    dragging: false,
    file: null,
    error_file_extension: '',
})

const setFormData = (name, value) => {
    formData.value[name] = value

    validateForm()
}

onBeforeMount(() => {
    if (!usePolicie('view_management') || blockedByMissingTeam(sessionStore.period)) {
        router.push('/auth/access-denied')
        return
    }
})

const enabledSaveData = ref(false)
const validateForm = () => {

    const { titulo, pagina} = formData.value
   
    if (titulo == null || titulo == '') return (enabledSaveData.value = false)
    if (pagina == null || pagina == '') return (enabledSaveData.value = false)
    if (body.value == null || body.value == '' || body.value == '\n') return (enabledSaveData.value = false)

    enabledSaveData.value = true
}

const saveData = () => {
    createResource()
}

const onEditorReady = (e) => {
    // e.container.querySelector('.ql-blank').innerHTML = body
}

const [loadingCreateUser, callToFetchCreateUser] = useFetchAndLoad()
const createResource = () => {
    const body_ = {
        title: formData.value.titulo,
        content: body.value,
        module: 'ayuda',
        section: String(formData.value.pagina ?? ''),
        is_active: true,
    }
    const fetch = async () => await callToFetchCreateUser(postInstructionsService(body_))
    const success = (res) => {
        
        router.push('/management/contents')
        alertsStore.setAlert({
            type: 'success',
            text: 'Instrucción creada exitosamente',
        })
     
    }
    const failed = (err) => {
        const raw = err?.response?.data
        const text = raw && typeof raw === 'object'
            ? Object.values(raw).flat().join(' ')
            : (typeof raw === 'string' ? raw : 'No se ha podido crear el enunciado')
        alertsStore.setAlert({ type: 'failed', text })
    }
    useAsync(fetch, success, failed, () => {})
}



const discard = () => {
    router.push('/management/contents')
}

const clearFileInput = () => {
    fileInput.value.value = null
    archiveData.value = null
    state.file = null
    validateForm()
}
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Contenidos', 'Enunciado e instrucciones']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row justify="space-between">
                    <v-col sm="12">
                        <v-form>
                            <TextsTitleSection>Crear enunciado</TextsTitleSection>
                            <div>
                                <v-row class="my-0">
                                    <v-col cols="auto" sm="12" md="12">
                                        <InputsText
                                            :name="'titulo'"
                                            :label="'Título'"
                                            :event="setFormData"
                                            :value="formData?.titulo"
                                        ></InputsText>
                                    </v-col>
                                </v-row>
                                <v-row>
                                    <v-col>
                                        <TextsTextSection style="font-weight: bold" class="mt-0">
                                            Detalle del botón
                                        </TextsTextSection>
                                    </v-col>
                                </v-row>
                                <v-row class="my-0">
                                    <v-col cols="auto" sm="12" md="6">
                                        <InputsText
                                            :name="'button_title'"
                                            :label="'Descripcion del botón'"
                                            :event="setFormData"
                                            :value="formData?.button_title"
                                        ></InputsText>
                                    </v-col>
                                    <v-col cols="auto" sm="12" md="6">
                                        <InputsUrl
                                            :name="'button_link'"
                                            :label="'Url del botón'"
                                            :event="setFormData"
                                            :value="formData?.button_link"
                                        ></InputsUrl>
                                    </v-col>
                                </v-row>

                                <v-row class="my-0">
                                    <v-col cols="auto" sm="12" md="12">
                                        <InputsNumber
                                            :name="'pagina'"
                                            :label="'Página'"
                                            :event="setFormData"
                                            :value="formData?.pagina"
                                        ></InputsNumber>
                                    </v-col>
                                 
                                </v-row>
                              

                                <v-row style="margin-bottom: 24px;">
                                    <v-col>
                                        <TextsTextSection style="font-weight: bold" class="mt-0">
                                            Descripción
                                        </TextsTextSection>
                                    </v-col>
                                </v-row>
                                <QuillEditor
                                    theme="snow"
                                    toolbar="essential"
                                    contentType="text"
                                    v-model:content="body"
                                    @ready="onEditorReady($event)"
                                    @textChange="validateForm()"
                                />

                                <v-row justify="end">
                                    <v-col cols="auto" style="display: flex; gap: 8px; margin: 24px 0px 0px 0px">
                                        <InputsBtnSecondary :event="discard"> Descartar </InputsBtnSecondary>
                                        <InputsBtnPrimary v-if="enabledSaveData" :event="saveData">
                                            Guardar cambios
                                        </InputsBtnPrimary>
                                        <InputsBtnPrimaryDisabled v-if="!enabledSaveData" :event="saveData">
                                            Guardar cambios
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
</style>
