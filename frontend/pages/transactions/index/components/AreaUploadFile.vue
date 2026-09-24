<script>
import { ref, reactive, toRefs } from 'vue'

import {
    getUrlUploadFileService,
    uploadFileService,
    getUploadFileStatusService,
    deleteTransactionsService,
    getArchivosService,
} from '~~/services/transactions'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~~/composables/useAsync'
import { useTheme } from 'vuetify'
import { useSessionStore } from '~~/stores/session.store'
import { useAlertsStore } from '~/stores/alerts.store'
import moment from 'moment-timezone';

export default {
    props: {
        uploadFileSuccess: { type: Function },
        validateFile: { type: Function },
        showDeleteFile: { type: Function },
    },

    setup(props) {
        const alertsStore = useAlertsStore()
        const [loading, callToFetch] = useFetchAndLoad()
        const sessionStore = useSessionStore()

        const fileInput = ref(null)
        const archiveData = ref(null)
        const processingUpload = ref(null)
        const nombre_archivo = ref(null)
        const enable_delete = ref(sessionStore.profile?.profile.policies.includes('delete_transactions'))
        const enable_upload = ref(sessionStore.profile?.profile.policies.includes('create_transactions'))
        const loading_upload = ref(null)
        const modal_outperiod = ref(false)
        const hide_delete = ref(false)
        const upload_file = ref(true)
        const outPeriod = ref(false)
        const fecha_cierre = ref(null)
        const fecha_actual = ref(null)
        const outTransactions = ref(true)

        const state = reactive({
            status: 10,
            dragging: false,
            file: null,
            error_file_extension: '',
        })

        const getUrl = (name) => {
            const fetch = async () => await callToFetch(getUrlUploadFileService(name))
            const success = (res) => {
                uploadFile(res)
                processingUpload.value = 46
            }
            const failed = (error) => {
                if (error.response.data?.message == 'Fuera del periodo definido') {
                    modal_outperiod.value = true
                    clearFileInput()
                }
                throw 'ERROR: Error al obtener la url de subida:: ' + error
            }
            useAsync(fetch, success, failed, () => {})
        }

        const uploadFile = ({ url, transaccion_id }) => {
            const fetch = async () => await callToFetch(uploadFileService(url, state.file))
            const success = (url) => {
                uploadFileService(url, state.file)
                getUploadFileStatus(transaccion_id)
                nombre_archivo.value = transaccion_id
                processingUpload.value = 92
            }
            const failed = (error) => {
                throw 'ERROR: Error al cargar el archivo en S3:: ' + error
            }
            useAsync(fetch, success, failed, () => {})
        }

        const getUploadFileStatus = (transaccion_id) => {
            const fetch = async () => await callToFetch(getUploadFileStatusService(transaccion_id))
            const success = (url) => {
                processingUpload.value = 100
                props.uploadFileSuccess()
                sessionStore.setTransaction({ nombre_archivo: nombre_archivo.value })

                alertsStore.setAlert({
                    type: 'success',
                    text: 'Transacciones informadas con éxito',
                })
            }
            const failed = (err) => {
                props.validateFile(err)
                processingUpload.value = 0
                clearFileInput()

                throw 'ERROR: Error al obtener resultados de la carga del archivo de transacciones:: ' + error
            }
            useAsync(fetch, success, failed, () => {})
        }

        const deleteFile = (nombre) => {
            const fetch = async () => await callToFetch(deleteTransactionsService(nombre))
            const success = (url) => {
                props.showDeleteFile()
            }

            const failed = (err) => {
                throw 'ERROR: Error al eliminar el archivo:: ' + err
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

        const closeModal = () => {
            modal_outperiod.value = false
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
                if (file.name.endsWith('.xls') || file.name.endsWith('.xlsx')) {
                    state.file = files[0]
                    state.dragging = false
                    state.error_file_extension = ''
                    processingUpload.value = 10
                    //nombre_archivo.value = file.name
                    getUrl(file.name)
                } else {
                    // console.log(`El archivo ${file.name} no es un archivo .xls o .xlsx y ha sido ignorado.`)
                    state.error_file_extension = `El archivo ${file.name} no es un archivo .xls o .xlsx y ha sido ignorado.`
                }
            } else {
                alert('Solo se permite cargar un archivo a la vez')
            }
        }

        const handleFileSelect = (e) => {
            const files = e.target.files
            const file = files[0]

            if (file.name.endsWith('.xls') || file.name.endsWith('.xlsx')) {
                state.file = files[0]
                fileInput.value.files = files
                processingUpload.value = 10
                nombre_archivo.value = file.name
                getUrl(file.name)
            } else {
                state.error_file_extension = `El archivo ${file.name} no es un archivo .xls o .xlsx y ha sido ignorado.`
                // console.log(`El archivo ${file.name} no es un archivo .xls o .xlsx y ha sido ignorado.`)
            }
        }

        const clearFileInput = () => {
            processingUpload.value = null
            fileInput.value.value = null
            archiveData.value = null
            state.file = null
            deleteFile(nombre_archivo.value)
            sessionStore.setTransaction({})
        }

        return {
            ...toRefs(state),
            fileInput,
            processingUpload,
            archiveData,
            nombre_archivo,
            enable_delete,
            enable_upload,
            loading_upload,
            modal_outperiod,
            hide_delete,
            upload_file,
            openFileExplorer,
            handleDragEnter,
            handleDragLeave,
            handleDragOver,
            handleDrop,
            handleFileSelect,
            clearFileInput,
            getUrl,
            deleteFile,
            uploadFile,
            closeModal,
        }
    },

    mounted() {
        const [loading, callToFetch] = useFetchAndLoad()
        const sessionStore = useSessionStore()
        const getArchiveStatus = () => {
            const fetch = async () => await callToFetch(getArchivosService())
            const success = (res) => {
                const sessionStore = useSessionStore()
                this.outTransactions = sessionStore?.period?.transacciones
                this.outPeriod = (sessionStore?.period?.habilitado == false) ? true : false
                let now = moment().tz("America/Santiago").format('YYYY-MM-DD HH:mm')
                this.fecha_actual = now

                this.fecha_cierre = (sessionStore?.period?.fecha_fin) ? 
                moment.utc(sessionStore?.period?.fecha_fin).format('YYYY-MM-DD HH:mm') 
                : now;                

                if (res.message.nombre_original) {
                    this.processingUpload = 100
                }

                if (res.delete_button == 'inactivo') {
                    this.hide_delete = true
                }

                if (res.upload_file !== 'activo') {
                    this.upload_file = false
                }

                const file_ = {
                    name: res.message.nombre_original,
                    size: 5000,
                }

                this.archiveData = res.message.nombre_original
                this.nombre_archivo = res.message.nombre_archivo
                sessionStore.setTransaction({ nombre_archivo: res.message.nombre_archivo })
                sessionStore.setTransactionGraph(!!(res.graphical_mode === 'activo'))
                this.loading_upload = false
            }

            const failed = (err) => {
                if (err?.response?.data?.message == 'Fuera del periodo definido') {
                    this.outPeriod = true
                }
                this.loading_upload = false

                throw 'ERROR: Error al obtener los datos de archivo:: ' + err
            }
            useAsync(fetch, success, failed, () => {})
        }
        const now = moment().tz('America/Santiago').format('YYYY-MM-DD HH:mm')
        this.fecha_actual = now
        this.fecha_cierre = sessionStore?.period?.fecha_fin
            ? moment.utc(sessionStore.period.fecha_fin).format('YYYY-MM-DD HH:mm')
            : now
        this.outTransactions = sessionStore?.period?.transacciones
        this.outPeriod = sessionStore?.period?.habilitado == false
        this.loading_upload = !!(this.enable_upload && !this.outPeriod)
        getArchiveStatus()
    },
}
</script>

<template>
    <div
        v-show="!(file || archiveData) && !loading_upload && !outPeriod && upload_file && enable_upload"
        class="box-dashed"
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

        <TextsTextSection v-show="error_file_extension !== ''" style="font-size: 12px; color: #ff0000">{{
            error_file_extension
        }}</TextsTextSection>
    </div>
    <div class="flex flex-col items-center justify-center content-center justify-items-center" v-show="loading_upload && enable_upload">
        <div style="width: 70px">
            <svg
                version="1.1"
                id="L9"
                xmlns="http://www.w3.org/2000/svg"
                xmlns:xlink="http://www.w3.org/1999/xlink"
                x="0px"
                y="0px"
                viewBox="0 0 100 100"
                enable-background="new 0 0 0 0"
                xml:space="preserve"
            >
                <path
                    fill="#0f69c4"
                    d="M73,50c0-12.7-10.3-23-23-23S27,37.3,27,50 M30.9,50c0-10.5,8.5-19.1,19.1-19.1S69.1,39.5,69.1,50"
                >
                    <animateTransform
                        attributeName="transform"
                        attributeType="XML"
                        type="rotate"
                        dur="1s"
                        from="0 50 50"
                        to="360 50 50"
                        repeatCount="indefinite"
                    />
                </path>
            </svg>
        </div>
    </div>
    <div style="width: 100%; display: flex; justify-content: center">
        <!-- <text-main style="text-align: center; padding: 24px" v-show="outPeriod">Fuera de periodo definido</text-main> -->
        <text-main
            style="text-align: center; padding: 36px 0px 24px 0px"
            v-show="!enable_upload && !outPeriod"
        >
            No cuenta con los permisos necesarios para subir archivos
        </text-main>
    </div>
    <div v-show="processingUpload > 0 && processingUpload < 100" class="box-upload">
        <div class="inline-flex" style="gap: 10px; padding: 10px">
            <img src="/img/doc-upload-blue.svg" alt="Icono de carga" />
            <div class="flex flex-column">
                <TextsTextSection style="font-weight: 700">{{ file?.name || '--' }}</TextsTextSection>
            </div>
        </div>
        <div class="flex flex-column" style="padding: 0px 10px">
            <div
                :style="{
                    width: `${processingUpload}%`,
                    transition: 'width .6s ease-in-out',
                    height: '3px',
                    backgroundColor: '#0F69c4',
                }"
            ></div>
            <TextsTextSection style="font-size: 12px">Adjuntando archivo</TextsTextSection>
        </div>
    </div>
    <div v-show="!loading_upload" class="inline-flex items-center w-full">
        <div class="box-download" v-if="outPeriod">
            
            <div class="inline-flex gap-5" v-if="fecha_actual > fecha_cierre || fecha_actual == fecha_cierre">
                <div style="width: auto">
                    <TextsTextSection style="font-weight: 700; color: #373737">
                        Fuera de periodo definido
                    </TextsTextSection>
                    <TextsTextSection style="font-size: 12">
                        En la próxima apertura se podrán cargar datos.
                    </TextsTextSection>
                </div>
            </div>
            <div v-else>
                <div class="inline-flex gap-5" v-if="archiveData">
                    <div style="width: auto">
                        <TextsTextSection style="font-weight: 700; color: #373737">
                            Nómina enviada
                        </TextsTextSection>
                        <TextsTextSection style="font-size: 12">
                            La nómina de procedimientos administrativos y tramitaciones fue actualizada por tu institución
                        </TextsTextSection>
                    </div>
                </div>
            </div>            
        </div>

        <div v-if="!outPeriod" class="inline-flex items-center w-full">
            <div v-show="processingUpload == 0 || processingUpload == 100" class="box-upload" style="height: 60px">
                <div class="inline-flex justify-between" style="row-gap: 3px; margin-top: 4px">
                    <div class="inline-flex" style="gap: 10px; width: 100%; align-items: center; margin-left: 20px">
                        <img
                            style="width: 24px"
                            :src="processingUpload == 100 ? '/img/check-green.svg' : '/img/info-upload-file.svg'"
                            alt=""
                        />
                        <div class="d-flex flex-column justify-center">
                            <TextsTextSection>{{ file?.name || archiveData }}</TextsTextSection>
                        </div>
                    </div>
                    <div v-show="(file || archiveData) && !hide_delete" style="width: auto">
                        <InputsBtnPrimary v-if="enable_delete" :event="clearFileInput"> Eliminar archivo </InputsBtnPrimary>
                    </div>
                </div>
            </div>
        </div>
    </div>
    <input accept=".xls,.xlsx" ref="fileInput" style="display: none" type="file" @change="handleFileSelect" />
    <v-dialog v-model="modal_outperiod" width="700">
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
                    box-shadow: 0px 1.8860000371932983px 1.8860000371932983px 0px rgba(0, 0, 0, 0.3),
                        0px 3.7720000743865967px 5.6579999923706055px 2.8289999961853027px rgba(0, 0, 0, 0.15);
                "
                class="flex flex-column justify-center"
            >
                <div class="inline-flex justify-between" style="border: #b3b3b3; margin-top: 3px; padding: 3px 5px">
                    <TextsTitleSection> Acción inválida </TextsTitleSection>
                    <img style="cursor: pointer" @click="closeModal" src="/img/close.svg" alt="close-icon" />
                </div>
                <div class="w-full flex flex-column text-center justify-center" style="padding: 16px">
                    <div class="w-auto">
                        <TextsTitleSection style="font-size: 16px; white-space: normal">
                            Usted se encuentra fuera de periodo y no cuenta con permisos de administrador.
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
</template>

<style lang="scss">
@use './settings';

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
    margin-top: 34px;
    padding: 24px;
}
</style>
