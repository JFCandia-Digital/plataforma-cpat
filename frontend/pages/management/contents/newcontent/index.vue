<script setup>
import { QuillEditor } from '@vueup/vue-quill'
import '@vueup/vue-quill/dist/vue-quill.snow.css'
import { ref, onMounted, watch } from 'vue'

import { postResourcesService } from '~/services/contents/postResources.service'
import { getResourceUploadService, uploadFileService } from '~/services/contents/getResourceUpload.service'
import { useAlertsStore } from '~/stores/alerts.store'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'

import { useAsync } from '~/composables/useAsync'
import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()

const router = useRouter()
const alertsStore = useAlertsStore()
const contador = ref(0)
const formData = ref({})
const selectType = ref(null)
const errorUrl = ref(false)
const type_docs = ref([
    { id: 1, text: 'Documento' },
    { id: 2, text: 'Video' },
    { id: 3, text: 'Enlace' },
])

watch(selectType, (newselectType) => {
    formData.value['type_doc'] = newselectType
    validateForm()
})

const body = ref(null)
const myEditor = ref(null)

const fileInput = ref(null)
const archiveData = ref(null)

const nombre_archivo = ref(null)

const state = reactive({
    dragging: false,
    file: null,
    error_file_extension: '',
})

onBeforeMount(() => {
    if (!usePolicie('view_management') || blockedByMissingTeam(sessionStore.period)) {
        router.push('/auth/access-denied')
        return
    }
})

const isValidUrl = (string) => {
    try {
        const fccUrl = new URL(string)
        return true
    } catch (err) {
        return false
    }
}

const setFormData = (name, value) => {
    formData.value[name] = value
    validateForm()
}

const enabledSaveData = ref(false)
const validateForm = () => {
    const { fecha_inicio, titulo, type_doc, url_resource, doc_description } = formData.value
    // console.log("####################################");
    // console.log("is valid: ", isValidUrl(url_resource) );
    // console.log("####################################");
    if (type_doc) {
        if (type_doc == null) {
            enabledSaveData.value = false
        } else {
            if (titulo == null || titulo == '') return (enabledSaveData.value = false)
            if (doc_description == null || doc_description == '') return (enabledSaveData.value = false)
            if (fecha_inicio == null || fecha_inicio == '') return (enabledSaveData.value = false)
            if (type_doc == 1 && state.file == null) return (enabledSaveData.value = false)
            if ([2, 3].includes(type_doc) && (url_resource == null || isValidUrl(url_resource) == false))
                return (enabledSaveData.value = false)
        }
        enabledSaveData.value = true
    } else {
        enabledSaveData.value = false
    }
}

const saveData = () => {
    createResource()
}

const onEditorReady = (e) => {
    // e.container.querySelector('.ql-blank').innerHTML = body
}

const [loadingCreateUser, callToFetchCreateUser] = useFetchAndLoad()
const createResource = () => {
    var nuevo_nombre_archivo = ''
    let document_type = ''
    let url_resour = formData.value.url_resource
    if (formData.value.type_doc == 1) {
        var indice_extension = nombre_archivo.value.lastIndexOf('.')
        nuevo_nombre_archivo =
            indice_extension === -1 ? nombre_archivo.value : nombre_archivo.value.substring(0, indice_extension)
        document_type = nombre_archivo.value.split('.').pop()
        url_resour = ''
    }
    const body_ = {
        //doc_title: nombre_archivo.value,
        doc_title: nuevo_nombre_archivo,
        title: formData.value.titulo,
        doc_description: formData.value.doc_description,
        //document_type: nombre_archivo.value.split('.')[1],
        document_type: document_type,
        publication_date: formData.value.fecha_inicio,
        document_size_mb: 10,
        fecha_actualizacion: new Date().toISOString(),
        doc_type: formData.value.type_doc,
        url_resource: url_resour,
    }
    const fetch = async () => await callToFetchCreateUser(postResourcesService(body_))
    const success = (res) => {
        const newId = res?.id ?? res?.['id: ']
        uploadFile(newId)
    }
    const failed = (err) => {
        const raw = err?.response?.data
        const text =
            raw && typeof raw === 'object'
                ? Object.values(raw).flat().join(' ')
                : typeof raw === 'string'
                  ? raw
                  : 'No se ha podido crear el recurso'
        alertsStore.setAlert({ type: 'failed', text })
    }
    useAsync(fetch, success, failed, () => {})
}

const uploadFile = (id) => {
    if (formData.value.type_doc == 1) {
        const fetch = async () => await callToFetchCreateUser(getResourceUploadService(id, nombre_archivo.value.split('.').pop()))
        const success = (res) => {
            let upload_link = res.url
            uploadFileService(upload_link, state.file)
            router.push('/management/contents')
            alertsStore.setAlert({
                type: 'success',
                text: 'Recurso creado exitosamente',
            })
        }
        const failed = (err) => {
            alertsStore.setAlert({
                type: 'failed',
                text: 'Error al crear el recurso',
            })
            throw new Error('ERROR: No se han podido crear el recurso:: ' + err)
        }
        useAsync(fetch, success, failed, () => {})
    } else {
        router.push('/management/contents')
        alertsStore.setAlert({
            type: 'success',
            text: 'Recurso creado exitosamente',
        })
    }
}

const openFileExplorer = () => {
    if (fileInput.value !== null) {
        const clickEvent = new MouseEvent('click', {
            view: window,
            bubbles: true,
            cancelable: false,
        })
        fileInput.value.dispatchEvent(clickEvent)
    }
}

const countCharacters = (e) => {
    if (e.key !== 'Backspace' && contador.value >= 200) return

    if (e.key === 'Backspace') {
        contador.value--
        return
    }

    contador.value++
    setFormData()
}

const discard = () => {
    router.push('/management/contents')
}

const handleDragEnter = (e) => {
    e.preventDefault()
    e.stopPropagation()
    state.dragging = true
}

const handleDragLeave = (e) => {
    e.preventDefault()
    e.stopPropagation()
    state.dragging = false
}

const handleDragOver = (e) => {
    e.preventDefault()
    e.stopPropagation()
}

const handleDrop = (e) => {
    e.preventDefault()
    e.stopPropagation()

    const files = e.dataTransfer.files
    const file = files[0]
    if (files.length === 1) {
        if (file.name.endsWith('.pdf') || file.name.endsWith('.png') || file.name.endsWith('.jpg')) {
            state.file = files[0]
            state.dragging = false
            state.error_file_extension = ''

            nombre_archivo.value = file.name
        } else {
            state.error_file_extension = `El archivo ${file.name} no es un archivo pdf, png, jpg y ha sido ignorado.`
        }
    } else {
        alert('Solo se permite cargar un archivo a la vez')
    }
}

const handleFileSelect = (e) => {
    const files = e.target.files
    const file = files[0]

    if (file.name.endsWith('.pdf') || file.name.endsWith('.png') || file.name.endsWith('.jpg')) {
        state.file = files[0]
        fileInput.value.files = files

        nombre_archivo.value = file.name
        validateForm()
    } else {
        state.error_file_extension = `El archivo ${file.name} no es un archivo pdf , png , jpg y ha sido ignorado.`
    }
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
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Contenidos', 'Recursos informativos']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row justify="space-between">
                    <v-col sm="12">
                        <v-form>
                            <TextsTitleSection>Crear recurso</TextsTitleSection>
                            <div>
                                <v-row class="mt-2">
                                    <TextsTextSection style="font-weight: bold" class="mt-0 ml-3">
                                        Tipo de recurso
                                    </TextsTextSection>
                                    <v-col class="pb-0" cols="auto" sm="12" md="12">
                                        <v-radio-group v-model="selectType">
                                            <template v-for="(type_doc, index) of type_docs" :key="index">
                                                <v-radio
                                                    :label="type_doc.text"
                                                    class="mb-2 text-text"
                                                    :color="'c_primary'"
                                                    :value="type_doc.id"
                                                    style="margin-left: 8px; width: 32%"
                                                >
                                                </v-radio>
                                            </template>
                                        </v-radio-group>
                                    </v-col>
                                </v-row>

                                <v-row class="mt-2">
                                    <TextsTextSection style="font-weight: bold" class="mt-0 ml-3">
                                        Título del recurso
                                    </TextsTextSection>
                                    <v-col class="pb-0" cols="auto" sm="12" md="12">
                                        <InputsText
                                            :name="'titulo'"
                                            :label="'Título'"
                                            :event="setFormData"
                                            :value="formData?.titulo"
                                        ></InputsText>
                                    </v-col>
                                </v-row>
                                <v-row class="mt-5">
                                    <v-col class="pb-0" cols="auto" sm="12" md="6">
                                        <InputsDatetime
                                            :name="'fecha_inicio'"
                                            :label="'Fecha y hora publicación'"
                                            :event="setFormData"
                                            :value="formData?.fecha_inicio"
                                        ></InputsDatetime>
                                    </v-col>
                                </v-row>

                                <v-row v-if="selectType == 1">
                                    <v-row>
                                        <v-col class="pb-0">
                                            <TextsTextSection style="font-weight: bold" class="mt-0">
                                                Subir archivo
                                            </TextsTextSection>
                                        </v-col>
                                    </v-row>
                                    <div
                                        v-if="selectType == 1"
                                        v-show="!(state.file || archiveData)"
                                        class="box-dashed mt-4"
                                        :class="{ dragging: dragging }"
                                        @dragenter.prevent="handleDragEnter"
                                        @dragleave.prevent="handleDragLeave"
                                        @dragover.prevent="handleDragOver"
                                        @drop.prevent="handleDrop"
                                        @click.prevent="() => openFileExplorer()"
                                    >
                                        <img src="/img/cloud-upload-blue.svg" alt="Icono de carga" />
                                        <div
                                            style="
                                                font-size: 12px;
                                                color: #808080;
                                                width: 200px;
                                                display: flex;
                                                align-items: center;
                                                text-align: center;
                                                color: #000000 !important;
                                            "
                                        >
                                            Arrastra archivo para subirlo o haz clic para seleccionarlo
                                        </div>

                                        <TextsTextSection
                                            v-show="error_file_extension !== ''"
                                            style="font-size: 12px; color: #ff0000"
                                        >
                                            {{ error_file_extension }}
                                        </TextsTextSection>
                                    </div>

                                    <div v-show="state.file || archiveData" class="inline-flex items-center w-full">
                                        <div v-show="true" class="box-upload" style="height: 60px">
                                            <div class="inline-flex justify-between" style="row-gap: 3px; margin-top: 4px">
                                                <div
                                                    class="inline-flex"
                                                    style="gap: 10px; width: 100%; align-items: center; margin-left: 20px"
                                                >
                                                    <img style="width: 24px" src="/img/check-green.svg" alt="" />
                                                    <div class="d-flex flex-column justify-center">
                                                        <TextsTextSection>{{ nombre_archivo || archiveData }}</TextsTextSection>
                                                    </div>
                                                </div>
                                                <div v-show="state.file || archiveData" style="width: auto">
                                                    <InputsBtnPrimary :event="clearFileInput">
                                                        Eliminar archivo
                                                    </InputsBtnPrimary>
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                    <input
                                        accept=".pdf,.jpg,.png"
                                        ref="fileInput"
                                        style="display: none"
                                        type="file"
                                        @change="handleFileSelect"
                                    />
                                </v-row>

                                <v-row class="mt-2" v-if="selectType != 1">
                                    <TextsTextSection style="font-weight: bold" class="mt-0 ml-3">
                                        Url del recurso
                                    </TextsTextSection>
                                    <v-col class="pb-0" cols="auto" sm="12" md="12">
                                        <InputsText
                                            :name="'url_resource'"
                                            :label="'Url'"
                                            :event="setFormData"
                                            :value="formData?.url_resource"
                                        ></InputsText>
                                        <span class="errorUrl" v-if="errorUrl">URL no válida</span>
                                    </v-col>
                                </v-row>

                                <v-row class="mb-1">
                                    <v-col class="pb-0">
                                        <TextsTextSection style="font-weight: bold" class="mt-0">
                                            Descripción de la publicación
                                        </TextsTextSection>
                                    </v-col>
                                </v-row>
                                <!-- <QuillEditor
                                    ref="myEditor"
                                    theme="snow"
                                    toolbar="essential"
                                    contentType="text"
                                    v
                                    @ready="onEditorReady($event)"
                                    @textChange="validateForm()"
                                /> -->

                                <v-textarea
                                    variant="outlined"
                                    auto-grow
                                    solo
                                    :name="'doc_description'"
                                    :value="formData?.doc_description"
                                    v-model="formData.doc_description"
                                    maxlength="200"
                                    @keydown="countCharacters"
                                />

                                <span class="contador">{{ contador }}/200</span>

                                <v-row class="mt-4" justify="end">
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

.contador {
    float: right;
    margin-bottom: 100px;
}
</style>
