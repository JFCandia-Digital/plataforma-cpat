<script setup>
import moment from '~/utils/customMoment'
import { QuillEditor } from '@vueup/vue-quill'
import '@vueup/vue-quill/dist/vue-quill.snow.css'
import { useAlertsStore } from '~/stores/alerts.store'
import { getResourcesByIdService } from '~/services/contents/getResourcesById.service'
import { getResourceUploadService, uploadFileService } from '~/services/contents/getResourceUpload.service'
import { patchResourceService } from '~/services/contents/patchResource.service'
import { getResourceDownloadService } from '~/services/contents/getResourceDownload.service'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useSessionStore } from '~/stores/session.store'
import { useAsync } from '~/composables/useAsync'

const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()
const router = useRouter()
const route = useRoute()
const resource_id = ref(route.params?.resource_id)
const contador = ref(0)
const fecha = ref(null)
const titulo = ref(null)
const description = ref(null)
const selectType = ref(null)
const doc_type = ref(null)
const url_resource = ref(null)
const body = ref(null)
const myEditor = ref(null)
const fileIsChange = ref(false)
const type_docs = ref([
    { id: 1, text: 'Documento' },
    { id: 2, text: 'Video' },
    { id: 3, text: 'Enlace' },
])

const fileInput = ref(null)
const archiveData = ref(null)

const nombre_archivo = ref(null)

const state = reactive({
    dragging: false,
    file: null,
    error_file_extension: '',
})

watch(selectType, (newselectType) => {
    doc_type.value = newselectType
    validateForm()
})

onBeforeMount(() => {
    if (!usePolicie('view_management') || blockedByMissingTeam(sessionStore.period)) router.push('/auth/access-denied')
})

onMounted(() => {
    getData(resource_id.value)
})

const enabledSaveData = ref(false)
const validateForm = () => {
    // if (titulo.value == null || titulo.value == '') return (enabledSaveData.value = false)
    // if (fecha.value == null || fecha.value == '') return (enabledSaveData.value = false)
    // if (state.file == null) return (enabledSaveData.value = false)
    // if (body.value == null || body.value == '' || body.value == '\n') return (enabledSaveData.value = false)

    // enabledSaveData.value = true
    if (doc_type.value) {
        if (doc_type.value == null) {
            enabledSaveData.value = false
        } else {
            if (titulo.value == null || titulo.value == '') return (enabledSaveData.value = false)
            if (fecha.value == null || fecha.value == '') return (enabledSaveData.value = false)
            if (doc_type.value == 1 && state.file == null) return (enabledSaveData.value = false)
            // if ((doc_type.value == 1 && body.value == null) || body.value == '' || body.value == '\n')
            //     return (enabledSaveData.value = false)
            if ([2, 3].includes(doc_type.value) && url_resource.value == null) return (enabledSaveData.value = false)
        }
        enabledSaveData.value = true
    } else {
        enabledSaveData.value = false
    }
}

const saveData = () => {
    updateResource()
}

const onEditorReady = (e) => {
    // e.container.querySelector('.ql-blank').innerHTML = body
}

const [loadingCreateUser, callToFetchCreateUser] = useFetchAndLoad()
const updateResource = () => {
    let url_resour = url_resource.value
    let document_type = ''
    let document_location = ''
    var nuevo_nombre_archivo = ''

    if (doc_type.value == 1) {
        var indice_extension = nombre_archivo.value.lastIndexOf('.')
        nuevo_nombre_archivo =
            indice_extension === -1 ? nombre_archivo.value : nombre_archivo.value.substring(0, indice_extension)
        document_type = nombre_archivo.value.split('.').pop()
        // El API arma s3://$S3_BUCKET_NAME/... (cert: bucket-cpat-cert). No reenviar host devel/prod.
        document_location = ''
        url_resour = ''
    }

    const body_ = {
        id: resource_id.value,
        doc_title: nuevo_nombre_archivo,
        doc_description: description.value,
        document_type: document_type,
        publication_date: fecha.value,
        document_size_mb: 10,
        document_location: document_location,
        title: titulo.value,
        subida_archivo: fileIsChange.value,
        fecha_actualizacion: new Date().toISOString(),
        doc_type: doc_type.value,
        url_resource: url_resour,
    }
    if (!document_location) delete body_.document_location

    const fetch = async () => await callToFetchCreateUser(patchResourceService(body_))
    const success = (res) => {
        let new_id = res

        if (fileIsChange.value) {
            uploadFile(res.iddoc || res.id || res['id: '])
        } else {
            router.push('/management/contents')
            alertsStore.setAlert({
                type: 'success',
                text: 'Recurso actualizado exitosamente',
            })
        }
    }
    const failed = (err) => {
        const raw = err?.response?.data
        const text = raw && typeof raw === 'object' ? Object.values(raw).flat().join(' ') : 'No se ha podido guardar el recurso'
        alertsStore.setAlert({ type: 'failed', text })
    }
    useAsync(fetch, success, failed, () => {})
}

const getData = (id) => {
    const fetch = async () => await callToFetchCreateUser(getResourcesByIdService(id))
    const success = (res) => {
        titulo.value = res.items[0].title
        selectType.value = res.items[0].doc_type
        url_resource.value = res.items[0].url_resource
        description.value = res.items[0].doc_description
        doc_type.value = res.items[0].doc_type
        let date_format = moment.utc(res.items[0].publication_date).format('YYYY-MM-DDTHH:mm')
        fecha.value = date_format
        //myEditor.value.setHTML(res.items[0].doc_description)
        if (res.items[0].doc_type == 1) {
            nombre_archivo.value = res.items[0].doc_title + '.' + res.items[0].document_type
            downloadFile(resource_id.value, nombre_archivo.value)
        }
        setTimeout(() => validateForm(), 500)
        validateForm()

        /** setear contador */
        contador.value = res.items[0].doc_description.length
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido crear el recurso:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const discard = () => {
    sessionStore.setContent('three')
    router.push('/management/contents')
}

const uploadFile = (id) => {
    if (doc_type.value == 1) {
        const fetch = async () => await callToFetchCreateUser(getResourceUploadService(id, nombre_archivo.value.split('.').pop()))
        const success = (res) => {
            let upload_link = res.url
            uploadFileService(upload_link, state.file)
            sessionStore.setContent('three')
            router.push('/management/contents')
            alertsStore.setAlert({
                type: 'success',
                text: 'Recurso editado exitosamente',
            })
        }
        const failed = (err) => {
            alertsStore.setAlert({
                type: 'failed',
                text: 'Error en la edición del recurso',
            })
            throw new Error('ERROR: No se han podido crear el recurso:: ' + err)
        }
        useAsync(fetch, success, failed, () => {})
    } else {
        sessionStore.setContent('three')
        router.push('/management/contents')
        alertsStore.setAlert({
            type: 'success',
            text: 'Recurso editado exitosamente',
        })
    }
}

const openDownload = () => {
    window.open(state.file, '_blank')
}
const downloadFile = (id, name) => {
    const fetch = async () =>
        await callToFetchCreateUser(getResourceDownloadService(id, name.split('.')[0], name.split('.').pop()))
    const success = (res) => {
        if (res.url) {
            state.file = res.url
        }
        // window.open(res, '_blank')
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido crear el recurso:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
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
    validateForm()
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
    fileIsChange.value = true

    const files = e.target.files
    const file = files[0]

    if (file.name.endsWith('.pdf') || file.name.endsWith('.png') || file.name.endsWith('.jpg')) {
        state.file = files[0]
        fileInput.value.files = files

        nombre_archivo.value = file.name
        validateForm()
    } else {
        state.error_file_extension = `El archivo ${file.name} no es un archivo pdf, png, jpg y ha sido ignorado.`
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
                            <TextsTitleSection>Editar recurso</TextsTitleSection>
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
                                <v-row class="my-2">
                                    <v-col cols="auto" sm="12" md="12">
                                        <TextsTextSection style="font-weight: bold" class="mt-0 ml-3">
                                            Título del recurso
                                        </TextsTextSection>
                                        <v-text-field
                                            class="text"
                                            :value="titulo"
                                            label="Título"
                                            variant="outlined"
                                            :density="
                                                !sessionStore.size
                                                    ? 'compact'
                                                    : sessionStore.size == 2
                                                      ? 'comfortable'
                                                      : 'default'
                                            "
                                            v-model="titulo"
                                            clear-icon="mdi:mdi-close"
                                            v-on:update:model-value="validateForm"
                                            hide-details
                                        ></v-text-field>
                                    </v-col>
                                </v-row>
                                <v-row class="my-0">
                                    <v-col cols="auto" sm="12" md="6">
                                        <v-text-field
                                            class="text"
                                            :value="fecha"
                                            :type="'datetime-local'"
                                            label="Fecha y hora de publicación"
                                            variant="outlined"
                                            :density="
                                                !sessionStore.size
                                                    ? 'compact'
                                                    : sessionStore.size == 2
                                                      ? 'comfortable'
                                                      : 'default'
                                            "
                                            v-model="fecha"
                                            clear-icon="mdi:mdi-close"
                                            v-on:update:model-value="validateForm"
                                            hide-details
                                        ></v-text-field>
                                    </v-col>
                                </v-row>
                                <v-row v-if="selectType == 1">
                                    <v-row>
                                        <v-col class="py-0">
                                            <TextsTextSection style="font-weight: bold" class="mt-0">
                                                Subir archivo
                                            </TextsTextSection>
                                        </v-col>
                                    </v-row>

                                    <div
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
                                            v-show="state.error_file_extension !== ''"
                                            style="font-size: 12px; color: #ff0000"
                                            >{{ state.error_file_extension }}</TextsTextSection
                                        >
                                    </div>

                                    <div v-show="state.file || archiveData" class="inline-flex items-center w-full">
                                        <div class="box-upload" style="height: 60px">
                                            <div class="inline-flex justify-between" style="row-gap: 3px; margin-top: 4px">
                                                <div
                                                    class="inline-flex"
                                                    style="gap: 10px; width: 100%; align-items: center; margin-left: 20px"
                                                >
                                                    <img style="width: 24px" src="/img/check-green.svg" alt="" />
                                                    <div
                                                        style="cursor: pointer"
                                                        @click="openDownload()"
                                                        class="d-flex flex-column justify-center"
                                                    >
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
                                        <v-text-field
                                            class="text"
                                            :value="url_resource"
                                            label="Url del recurso"
                                            variant="outlined"
                                            :density="
                                                !sessionStore.size
                                                    ? 'compact'
                                                    : sessionStore.size == 2
                                                      ? 'comfortable'
                                                      : 'default'
                                            "
                                            v-model="url_resource"
                                            clear-icon="mdi:mdi-close"
                                            v-on:update:model-value="validateForm"
                                            hide-details
                                        ></v-text-field>
                                    </v-col>
                                </v-row>

                                <v-row class="mb-1">
                                    <v-col class="pb-0">
                                        <TextsTextSection style="font-weight: bold" class="mt-0"> Descripción </TextsTextSection>
                                    </v-col>
                                </v-row>
                                <!-- <QuillEditor
                                ref="myEditor"
                                    theme="snow"
                                    toolbar="essential"
                                    contentType="text"
                                    v-model:content="body"
                                    @ready="onEditorReady($event)"
                                    @textChange="validateForm()"
                                /> -->

                                <v-textarea
                                    variant="outlined"
                                    auto-grow
                                    solo
                                    v-model="description"
                                    :name="'doc_description'"
                                    maxlength="200"
                                    @keydown="countCharacters"
                                    v-on:update:model-value="validateForm"
                                />

                                <span class="contador">{{ contador }}/200</span>

                                <v-row class="mt-5" justify="end">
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
