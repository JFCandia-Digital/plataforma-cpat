<script setup>
import { QuillEditor } from '@vueup/vue-quill'
import '@vueup/vue-quill/dist/vue-quill.snow.css'
import { useAlertsStore } from '~/stores/alerts.store'
import { getNotificationsByIdService } from '~/services/contents/getNotificationsById.service'

import { putNotificationService } from '~/services/contents/putNotification.service'

import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useSessionStore } from '~/stores/session.store'
import { useAsync } from '~/composables/useAsync'

const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()
const router = useRouter()
const route = useRoute()
const resource_id = ref(route.params?.instruction_id)
const pagina = ref(null)
const button_link = ref(null)
const button_title = ref(null)
const titulo = ref(null)
const id = ref(null)

const body = ref(null)
const is_part = ref(null)
const myEditor = ref(null)
const fileInput = ref(null)
const archiveData = ref(null)

const nombre_archivo = ref(null)

const state = reactive({
    dragging: false,
    file: null,
    error_file_extension: '',
})

onMounted(() => {
    getData(resource_id.value)
})

onBeforeMount(() => {
    if (!usePolicie('view_management') || blockedByMissingTeam(sessionStore.period)) router.push('/auth/access-denied')
})

const enabledSaveData = ref(false)
const isFormValid = () => {
    if (titulo.value == null || titulo.value == '') return false
    if (body.value == null || body.value == '' || body.value == '\n') return false
    return true
}

const validateForm = () => {
    enabledSaveData.value = isFormValid()
}

const saveData = () => {
    updateResource()
}

const onEditorReady = (e) => {
    // e.container.querySelector('.ql-blank').innerHTML = body
}

const [loadingCreateUser, callToFetchCreateUser] = useFetchAndLoad()
const updateResource = () => {
    const body_ = {
        id: id.value,
        subject: titulo.value,
        body: myEditor.value.getHTML(),

        is_active: is_part.value === 'true',
    }
    const fetch = async () => await callToFetchCreateUser(putNotificationService(body_))
    const success = (res) => {
        sessionStore.setContent('two')
        router.push('/management/contents')
        alertsStore.setAlert({
            type: 'success',
            text: 'Instrucción creada exitosamente',
        })
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido crear el recurso:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const getData = (id_) => {
    const fetch = async () => await callToFetchCreateUser(getNotificationsByIdService(id_))
    const success = (res) => {
        titulo.value = res.items[0].subject

        id.value = res.items[0].id
        is_part.value = res.items[0].is_active ? 'true' : ''
        myEditor.value.setHTML(res.items[0].body)
        //body.value = res.items[0].body
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido crear el recurso:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const discard = () => {
    sessionStore.setContent('two')
    router.push('/management/contents')
}
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Contenidos', 'Notificaciones automáticas']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row justify="space-between">
                    <v-col sm="12">
                        <v-form>
                            <TextsTitleSection>Editar notificación</TextsTitleSection>
                            <div>
                                <v-row class="my-2">
                                    <v-col cols="auto" sm="12" md="12">
                                        <v-text-field
                                            class="text"
                                            :value="titulo"
                                            label="Ingrese asunto"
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

                                <v-row class="mb-0">
                                    <v-col>
                                        <TextsTextSection style="font-weight: bold" class="mt-0"> Descripción </TextsTextSection>
                                    </v-col>
                                </v-row>
                                <QuillEditor
                                    ref="myEditor"
                                    theme="snow"
                                    toolbar="essential"
                                    contentType="text"
                                    v-model:content="body"
                                    @ready="onEditorReady($event)"
                                    @textChange="validateForm()"
                                />
                                <v-col class="pa-0 my-5 mb-2">
                                    <TextsTextSection style="font-weight: bold" class="mt-0"
                                        >¿Estado de notificación?</TextsTextSection
                                    >
                                    <v-radio-group v-model="is_part" inline>
                                        <v-radio class="mr-5" label="Activado" value="true" :color="'c_primary'"></v-radio>
                                        <v-radio label="Desactivado" value="" :color="'c_primary'"></v-radio>
                                    </v-radio-group>
                                </v-col>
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
