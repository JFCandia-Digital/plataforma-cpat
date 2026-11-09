<script setup>
import BtnDownloadFile from './BtnDownloadFile.vue'
import AreaUploadFile from './AreaUploadFile.vue'
import { useRouter } from 'nuxt/app'
import TransactionsChart from './TransactionsChart.vue'
import { useSessionStore } from '~~/stores/session.store'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { Icon } from '@iconify/vue'

const reloadChart = ref(0)
const archiveFilename = ref(null)
const showFinalStep = ref(false)
const sessionStore = useSessionStore()
const showModal = ref(false)
const showModalSucces = ref(false)
const errorMessage = ref(null)

const [loading, callToFetch] = useFetchAndLoad()

onMounted(() => {})

const setShowFinalStep = (value) => {
    showFinalStep.value = true
    openUploadFileSucessModal()
}

const router = useRouter()
const goToHome = () => {
    router.push('/home')
    sessionStore.changeRoute('/home')
}

const DeleteFile = () => {
    showFinalStep.value = false
}

const openValidateModal = (item) => {
    if (item.response.data.message == 'Error: no se encuentra el archivo indicado') {
        errorMessage.value = item.response.data.message
    } else {
        item.response.data && (showModal.value = true)

        errorMessage.value = item.response.data
    }

    /* stateStore.setModal({
        show: true,
        width: '700',
        title: "La planilla de transacciones presenta errores",
        text: "Al parecer el archivo cargado tiene errores que debes corregir",
        list: item.response.data.message,
        infoText: "Para mayor información de sus errores en la planilla, se descargará un documento con el detalle de estos. Una vez corregido los errores, debe cargar nuevamente la planilla de transacciones.",
        callbackFnText: "Descargar errores",
        callbackFn: item.response.data.url ? () => downloadValidateFile(item.response.data.url): false,
    }) */
}

const downloadValidateFile = (url) => {
    window.open(url, '_blank')
}

const openUploadFileSucessModal = () => {
    reloadChart.value++
    showModalSucces.value = true

    /* stateStore.setModal({
        show: true,
        width: 'max-w-[500px] w-[500px]',
        title: "¡Planilla de transacciones cargada con éxito!",
        text: "La planilla de transacciones por mes y canal de atención, ha sido cargada exitosamente en la plataforma.",
        callbackFnText: "Aceptar",
        callbackFn: closeModal,
    }) */
}

const closeModal = () => {
    /* stateStore.setShowModal(false) */
    showModal.value = false
    showModalSucces.value = false
    errorMessage.value = null
}
</script>

<template>
    <div style="padding-top: 8px; display: flex; flex-direction: column; margin-top: 20px">
        <div class="inline-flex w-full">
            <div style="width: 60px; margin-right: 10px">
                <div class="number-circular">
                    <TextsTitleSection>1</TextsTitleSection>
                </div>
                <div class="line-styled"></div>
            </div>
            <div class="d-flex flex-column gap-2 w-full">
                <TextsSubtitleSection style="color: var(--darkText) !important">
                    Descargue planilla de transacciones
                </TextsSubtitleSection>
                <TextsTextSection>
                    La siguiente planilla contiene la nómina de procedimientos administrativos y tramitaciones y sus canales de
                    atención informados en la sección de Registro de procedimientos y tramitaciones de su institución.
                </TextsTextSection>
                <div>
                    <btn-download-file />
                </div>
            </div>
        </div>
        <div class="inline-flex w-full">
            <div class="d-flex flex-column" style="width: 48px; margin-right: 22px">
                <div class="number-circular">
                    <TextsTitleSection>2</TextsTitleSection>
                </div>
                <div class="line-styled"></div>
            </div>
            <div>
                <TextsSubtitleSection style="color: var(--darkText) !important">
                    Complete y cargue planilla de transacciones
                </TextsSubtitleSection>
                <TextsTextSection>
                    En la planilla no deben existir campos en blanco, si durante un período (mes) no hubo transacciones debe
                    indicar "0", en el caso de que no cuente con un registro de información debe indicar "Sin información". La
                    planilla no debe ser modificada, no puede agregar ni eliminar canales (filas) ni meses (columnas). Si se
                    altera la planilla o existen campos en blanco, no podrá cargar la planilla en la plataforma.
                </TextsTextSection>
                <div v-show="true">
                    <area-upload-file
                        :uploadFileSuccess="setShowFinalStep"
                        :validateFile="openValidateModal"
                        :showDeleteFile="DeleteFile"
                    />
                    <TextsTextSection
                        style="color: red !important ; width: 100%; display: flex; justify-content: center"
                        v-if="errorMessage === 'Error: no se encuentra el archivo indicado'"
                    >
                        {{ errorMessage }}
                    </TextsTextSection>
                </div>
            </div>
        </div>
        <div class="inline-flex w-full">
            <div class="d-flex flex-column" style="width: 60px; margin-right: 10px">
                <div class="number-circular">
                    <TextsTitleSection>3</TextsTitleSection>
                </div>
                <div :class="showFinalStep ? 'line-styled' : 'last-line-styled'"></div>
            </div>
            <div style="width: 100%">
                <TextsSubtitleSection style="color: var(--darkText) !important">
                    Visualice las transacciones informadas
                </TextsSubtitleSection>
                <TextsTextSection>
                    En el siguiente gráfico se visualizan las transacciones por mes y canal transaccional, en base a la última
                    planilla cargada en el paso anterior.
                </TextsTextSection>
                <div class="w-full d-flex justify-center" style="margin: 3px 0px; padding: 5px 0px; height: auto">
                    <div class="flex justify-center" style="max-width: 700px; width: 100%">
                        <transactions-chart :key="reloadChart" />
                    </div>
                </div>
            </div>
        </div>
        <div v-show="showFinalStep" class="inline-flex w-full" style="width: 100%">
            <div style="display: flex; flex-direction: column; width: 60px; margin-right: 10px">
                <div class="check-circular">
                    <img src="/img/check-white.svg" alt="Icono de ok" />
                </div>
                <div style="margin-left: 22px; width: 4px; background-color: #0f69c4"></div>
            </div>
            <div class="d-flex flex-column" style="padding: 0px 0px 7px 0px; gap: 2px; width: 100%">
                <TextsSubtitleSection style="color: var(--darkText) !important"
                    >Transacciones informadas con éxito</TextsSubtitleSection
                >
                <TextsTextSection
                    >Si tu institución ya ha completado el módulo de registro de procedimientos administrativos y tramitaciones,
                    el/la coordinador(a) deberá acceder al módulo de inicio y enviar la información de
                    actualización.</TextsTextSection
                >
                <div class="inline-flex justify-between mt-5">
                    <div></div>

                    <InputsBtnPrimary class="mb-2 mr-2" :event="goToHome" icon="material-symbols:arrow-right">
                        Ir al home
                    </InputsBtnPrimary>
                </div>
            </div>
        </div>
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
                        <TextsTitleSection> La planilla de transacciones presenta errores </TextsTitleSection>
                        <img style="cursor: pointer" @click="closeModal" src="/img/close.svg" alt="close-icon" />
                    </div>
                    <div class="w-full flex flex-column text-center justify-center" style="padding: 16px">
                        <div class="w-auto">
                            <TextsTextSection style="font-size: 16px"
                                >Al parecer el archivo cargado tiene errores que debes corregir</TextsTextSection
                            >
                        </div>
                        <div class="flex mt-5 flex-wrap justify-center w-full items-center" v-show="true">
                            <div style="width: 90%; display: flex; flex-wrap: wrap">
                                <div
                                    style="width: 50%; display: flex; justify-content: flex-start"
                                    v-for="(item, index) of errorMessage?.message"
                                    :key="index"
                                >
                                    <div class="w-auto inline-flex" style="gap: 10px; padding: 10px 0px">
                                        <img src="/img/info.svg" alt="info-icon" />
                                        <TextsTextSection style="font-size: 12px; font-weight: 700">{{ item }}</TextsTextSection>
                                    </div>
                                </div>
                            </div>
                        </div>
                        <div class="w-full flex justify-center mt-5 align-center">
                            <div
                                class="flex flex-column"
                                style="
                                    background-color: #e7f0f9;
                                    text-align: left;
                                    border-radius: 10px;
                                    gap: 2px;
                                    width: 450px;
                                    padding: 10px 10px 30px 10px;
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
                        <TextsTitleSection> ¡Planilla de transacciones cargada con éxito! </TextsTitleSection>
                        <img style="cursor: pointer" @click="closeModal" src="/img/close.svg" alt="close-icon" />
                    </div>
                    <div class="w-full flex flex-column text-center justify-center" style="padding: 16px">
                        <div class="w-auto">
                            <TextsTitleSection style="font-size: 16px; white-space: normal">
                                La planilla de transacciones por mes y canal transaccional, ha sido cargada exitosamente en la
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
    </div>
</template>

<style lang="scss">
@use './settings';

.number-circular {
    display: flex;
    align-items: center;
    justify-content: center;
    background-color: var(--bgPrimary);
    width: 48px;
    height: 48px;
    border-radius: 24px;
    border: 4px solid var(--tableHeader);
    padding-top: 1px;
}

.check-circular {
    display: flex;
    align-items: center;
    justify-content: center;
    background-color: var(--tableHeader);
    color: #1a1a1a;
    width: 48px;
    height: 48px;
    border-radius: 24px;
    border: 4px solid var(--tableHeader);
}

.line-styled {
    margin-left: 22px;
    width: 4px;
    height: calc(100% - 48px);
    background-color: var(--tableHeader);
}

.last-line-styled {
    height: 0px;
    margin-left: 22px;
    width: 4px;
    background-color: var(--tableHeader);
}
</style>
