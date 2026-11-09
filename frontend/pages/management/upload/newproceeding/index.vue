<script setup>
import '@vueup/vue-quill/dist/vue-quill.snow.css'

import { getUploadUrlTransactionsService } from '~/services/upload/getUploadUrlTransactions.service'
import { getUploadTemplateTransactionsService } from '~/services/upload/getUploadTemplateTransactions.service'
import { postUploadTransactionService } from '~/services/upload/postUploadTransaction.service'
import { useAlertsStore } from '~/stores/alerts.store'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { uploadFileService } from '~/services/contents/getResourceUpload.service'
import { getInstitutionsService } from '~/services/users/getInstitutions.service'
import { useAsync } from '~/composables/useAsync'

const router = useRouter()
const alertsStore = useAlertsStore()
const formData = ref({})

const body = ref(null)

const fileInput = ref(null)
const showModal = ref(false)
const archiveData = ref(null)
const errorMessage = ref(null)
const oaes_list = ref(null)
const selected_oae = ref(null)
const nombre_archivo = ref(null)
const loadingfetch = ref(false)
const showModalSucces = ref(false)
const state = reactive({
    dragging: false,
    file: null,
    error_file_extension: '',
})

const [loadingGetOaes, callToFetchGetOaes] = useFetchAndLoad()

onBeforeMount(() => {
    if (!usePolicie('view_management')) router.push('/auth/access-denied')
    setTimeout(() => {
        getOaes()
    }, 500)
})

const enabledSaveData = ref(false)
const validateForm = () => {
    if (state.file == null || selected_oae.value === null) {
        return (enabledSaveData.value = false)
    } else {
        enabledSaveData.value = true
    }
}

const saveData = () => {
    uploadFile()
}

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

const downloadValidateFile = (url) => {
    window.open(url[0][0].url[0], '_blank')
}

const [loadingCreateUser, callToFetchCreateUser] = useFetchAndLoad()
const [loadingUrl, callToFetchUrl] = useFetchAndLoad()
const createResource = () => {
    const fetch = async () =>
        await callToFetchCreateUser(postUploadTransactionService(nombre_archivo.value, selected_oae.value.value))
    const success = (res) => {
        //sessionStore.setContent('proceedings')
        loadingfetch.value = false
        //router.push('/management/upload')
        showModalSucces.value = true
        //sessionStore.setContent('proceedings')
        alertsStore.setAlert({
            type: 'success',
            text: 'Procedimientos cargados exitosamente',
        })
    }
    const failed = (err) => {
        loadingfetch.value = false
        showModal.value = true
        errorMessage.value = err.response.data
        alertsStore.setAlert({
            type: 'failed',
            text: 'Error al cargar procedimientos',
        })

        throw 'ERROR: No se han podido realizar la carga masiva:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const uploadFile = () => {
    loadingfetch.value = true
    const fetch = async () => await callToFetchUrl(getUploadUrlTransactionsService(nombre_archivo.value))
    const success = (res) => {
        let upload_link = res.url[0]

        uploadFileService(upload_link, state.file)

        setTimeout(() => {
            createResource()
        }, 1000)
    }
    const failed = (err) => {
        loadingfetch.value = false
        alertsStore.setAlert({
            type: 'failed',
            text: 'Error al subir el archivo',
        })
        throw 'ERROR: No se han podido crear el recurso:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}

const downloadTemplate = () => {
    const fetch = async () => await callToFetchCreateUser(getUploadTemplateTransactionsService())
    const success = (res) => {
        if (res.message) {
        } else {
            window.open(res.url[0], '_blank')
        }
    }
    const failed = (err) => {
        alertsStore.setAlert({
            type: 'failed',
            text: 'Error al cargar la plantilla',
        })
        throw 'ERROR: No se han podido obtener la plantilla:: ' + err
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

const discard = () => {
    router.push('/management/upload')
}

const closeModal = () => {
    /* stateStore.setShowModal(false) */
    showModal.value = false
    showModalSucces.value = false
    //clearFileInput()
    errorMessage.value = null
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
        if (file.name.endsWith('.xlsx')) {
            state.file = files[0]
            state.dragging = false
            state.error_file_extension = ''
            fileInput.value.files = files
            nombre_archivo.value = file.name
            validateForm()
        } else {
            state.error_file_extension = `El archivo ${file.name} no es un archivo .xlsx y ha sido ignorado.`
        }
    } else {
        alert('Solo se permite cargar un archivo a la vez')
    }
}

const handleFileSelect = (e) => {
    const files = e.target.files
    const file = files[0]

    if (file.name.endsWith('.xlsx') || file.name.endsWith('.xlsx')) {
        state.file = files[0]
        fileInput.value.files = files

        nombre_archivo.value = file.name
        validateForm()
    } else {
        state.error_file_extension = `El archivo ${file.name} no es un archivo .xlsx y ha sido ignorado.`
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
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Carga masiva', 'Carga masiva de procedimientos y tramitaciones']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row justify="space-between">
                    <v-col sm="12">
                        <v-form>
                            <div style="display: flex; gap: 24px; flex-direction: column; align-items: flex-start">
                                <TextsTitleSection>Carga masiva de procedimientos y tramitaciones</TextsTitleSection>
                                <TextsTextSection>
                                    Para realizar una carga masiva de información debes descargar la planilla de carga , una vez
                                    que se encuentra completa y sin errores debes adjunta el archivo</TextsTextSection
                                >

                                <v-row>
                                    <v-col class="py-0 mb-3">
                                        <TextsTextSection style="font-weight: bold" class="mt-4 mb-2">
                                            1. Descarga la planilla de carga
                                        </TextsTextSection>
                                        <InputsBtnPrimary :event="downloadTemplate">
                                            Descargar planilla de carga
                                        </InputsBtnPrimary>
                                    </v-col>
                                </v-row>
                                <v-row style="width: 350px">
                                    <v-col class="py-0 mb-3">
                                        <TextsTextSection style="font-weight: bold" class="mt-4 mb-2">
                                            2. Seleccione la institución
                                        </TextsTextSection>
                                        <v-autocomplete
                                            v-if="oaes_list"
                                            v-model="selected_oae"
                                            :items="oaes_list"
                                            item-title="title"
                                            item-value="value"
                                            density="compact"
                                            hide-detail
                                            return-object
                                            label="Seleccione Institución"
                                            variant="outlined"
                                            menu-icon="mdi:mdi-chevron-down"
                                            clear-icon="mdi:mdi-close"
                                            no-data-text="No hay registros"
                                            @update:model-value="() => validateForm()"
                                            clearable
                                        ></v-autocomplete>
                                        <v-autocomplete
                                            v-if="!oaes_list"
                                            item-title="title"
                                            item-value="value"
                                            density="compact"
                                            label="Seleccione Institución"
                                            variant="outlined"
                                            menu-icon="mdi:mdi-chevron-down"
                                            clear-icon="mdi:mdi-close"
                                            no-data-text="No hay registros"
                                            :loading="true"
                                            clearable
                                        ></v-autocomplete>
                                    </v-col>
                                </v-row>
                                <v-row>
                                    <v-col class="py-0">
                                        <TextsTextSection style="font-weight: bold" class="my-0 py-0">
                                            3. Selecciona el archivo a adjuntar
                                        </TextsTextSection>
                                    </v-col>
                                </v-row>

                                <div
                                    v-show="!(state.file || archiveData)"
                                    class="box-dashed my-0"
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
                                        >{{ error_file_extension }}</TextsTextSection
                                    >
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
                                                <InputsBtnPrimary :event="clearFileInput"> Eliminar archivo </InputsBtnPrimary>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                                <input
                                    accept=".xlsx"
                                    ref="fileInput"
                                    style="display: none"
                                    type="file"
                                    @change="handleFileSelect"
                                />
                            </div>

                            <v-row justify="end">
                                <v-col cols="auto" style="display: flex; gap: 8px; margin: 24px 0px 0px 0px">
                                    <InputsBtnSecondary :event="discard"> Descartar </InputsBtnSecondary>
                                    <InputsBtnPrimary
                                        :icon="'material-symbols:save-outline'"
                                        v-if="enabledSaveData"
                                        :event="saveData"
                                        :loading="loadingfetch"
                                    >
                                        Guardar cambios
                                    </InputsBtnPrimary>
                                    <InputsBtnPrimaryDisabled
                                        :icon="'material-symbols:save-outline'"
                                        v-if="!enabledSaveData"
                                        :event="saveData"
                                    >
                                        Guardar cambios
                                    </InputsBtnPrimaryDisabled>
                                </v-col>
                            </v-row>
                        </v-form>
                    </v-col>
                </v-row>
            </TransitionsSlideX>
        </CardsSection>
        <v-dialog v-model="showModal" width="700">
            <div
                style="
                    position: fixed;
                    width: 100%;
                    height: 100%;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    z-index: 10;
                "
            >
                <div
                    style="
                        width: 700px;
                        padding: 18px 18px;
                        background-color: white;
                        box-shadow:
                            0px 1.8860000371932983px 1.8860000371932983px 0px rgba(0, 0, 0, 0.3),
                            0px 3.7720000743865967px 5.6579999923706055px 2.8289999961853027px rgba(0, 0, 0, 0.15);
                    "
                    class="flex flex-column justify-center"
                >
                    <div class="inline-flex justify-between" style="border: #b3b3b3; margin-top: 3px; padding: 3px 5px">
                        <TextsTitleSection> La planilla de carga presenta errores </TextsTitleSection>
                        <img style="cursor: pointer" @click="closeModal" src="/img/close.svg" alt="close-icon" />
                    </div>
                    <div class="w-full flex flex-column text-center justify-center" style="padding: 16px">
                        <div class="w-auto">
                            <TextsTextSection style="font-size: 16px"
                                >Al parecer el archivo cargado tiene errores que debes corregir</TextsTextSection
                            >
                        </div>
                        <div class="flex mt-5 flex-wrap justify-center w-full items-center" v-show="true">
                            <div
                                class="flex flex-column"
                                style="
                                    background-color: #e7f0f9;
                                    text-align: left;
                                    border-radius: 10px;
                                    gap: 2px;

                                    width: 100%;
                                    padding: 20px;
                                "
                                v-show="true"
                            >
                                <TextsTitleSection style="color: #003704; font-size: 16px; font-weight: 500"
                                    ><u>Atención:</u></TextsTitleSection
                                >
                                <TextsTextSection style="font-size: 12px">
                                    Para mayor información de sus errores en la planilla, se descargará un documento con el
                                    detalle de estos. Una vez corregido los errores, debe cargar nuevamente la planilla de
                                    transacciones.
                                </TextsTextSection>
                            </div>
                        </div>
                    </div>
                    <div class="inline-flex justify-between">
                        <div></div>
                        <div class="inline-flex">
                            <div v-if="errorMessage?.url">
                                <InputsBtnPrimary :event="() => downloadValidateFile(errorMessage.url)">
                                    Descargar errores
                                </InputsBtnPrimary>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </v-dialog>

        <v-dialog v-model="showModalSucces" width="700">
            <div
                style="
                    position: fixed;
                    width: 100%;
                    height: 100%;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    z-index: 10;
                "
            >
                <div
                    style="
                        width: 700px;
                        padding: 18px 18px;
                        background-color: white;
                        box-shadow:
                            0px 1.8860000371932983px 1.8860000371932983px 0px rgba(0, 0, 0, 0.3),
                            0px 3.7720000743865967px 5.6579999923706055px 2.8289999961853027px rgba(0, 0, 0, 0.15);
                    "
                    class="flex flex-column justify-center"
                >
                    <div class="inline-flex justify-between" style="border: #b3b3b3; margin-top: 3px; padding: 3px 5px">
                        <TextsTitleSection> ¡Planilla de procedimientos y tramitaciones cargada con éxito! </TextsTitleSection>
                        <img style="cursor: pointer" @click="closeModal" src="/img/close.svg" alt="close-icon" />
                    </div>
                    <div class="w-full flex flex-column text-center justify-center" style="padding: 16px">
                        <div class="w-auto">
                            <TextsTitleSection style="font-size: 16px; white-space: normal">
                                La planilla de carga masiva de procedimientos y tramitaciones, ha sido cargada exitosamente en la
                                plataforma.
                            </TextsTitleSection>
                        </div>
                    </div>
                    <div class="inline-flex justify-between">
                        <div></div>
                        <div class="inline-flex">
                            <div v-if="true">
                                <InputsBtnPrimary :event="() => closeModal()"> Aceptar </InputsBtnPrimary>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </v-dialog>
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
