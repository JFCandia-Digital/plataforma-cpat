<script setup>
import { QuillEditor } from '@vueup/vue-quill'
import '@vueup/vue-quill/dist/vue-quill.snow.css'
import { useAlertsStore } from '~/stores/alerts.store'
import { getInstructionsByIdService } from '~/services/contents/getInstructionsById.service'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useSessionStore } from '~/stores/session.store'
import { useAsync } from '~/composables/useAsync'
import { patchInstructionService } from '~/services/contents/patchInstruction.service'

const sectionIdContents = ['16', '17', '18']
const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()
const router = useRouter()
const route = useRoute()
const resource_id = ref(route.params?.instruction_id)
const boxes = ref([])
const sections = ref([])

const titulo = ref(null)
const is_active = ref(null)
const body = ref(null)
const resData = ref({})

const state = reactive({
    dragging: false,
    file: null,
    error_file_extension: '',
})

onBeforeMount(() => {
    if (!usePolicie('view_management') || blockedByMissingTeam(sessionStore.period)) router.push('/auth/access-denied')
    setTimeout(() => {
        getData(resource_id.value)
    }, 500)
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
        ...resData.value,
        is_active: is_active.value === 'true',
        title: titulo.value,
        content: sectionIdContents.includes(resource_id.value) ? JSON.stringify(boxes.value) : body.value,
        last_update: new Date().toISOString(),
    }
    const fetch = async () => await callToFetchCreateUser(patchInstructionService(body_))
    const success = (res) => {
        sessionStore.setContent('one')
        router.push('/management/contents')
        alertsStore.setAlert({
            type: 'success',
            text: 'Instrucción editada exitosamente',
        })
    }
    const failed = (err) => {
        const raw = err?.response?.data
        const text = raw && typeof raw === 'object' ? Object.values(raw).flat().join(' ') : 'No se ha podido guardar el enunciado'
        alertsStore.setAlert({ type: 'failed', text })
    }
    useAsync(fetch, success, failed, () => {})
}

const getData = (id_) => {
    const fetch = async () => await callToFetchCreateUser(getInstructionsByIdService(id_))
    const success = (res) => {
        /**
         * Condicional para content de tipo array
         */
        resData.value = res.items[0]
        titulo.value = res.items[0].title
        is_active.value = res.items[0].is_active ? 'true' : ''
        body.value = res.items[0].content
        if (sectionIdContents.includes(id_)) {
            if (resource_id.value == 18) {
                boxes.value = getFormatSection(JSON.parse(res.items[0].content.replaceAll('\n', '')))
            } else {
                boxes.value = JSON.parse(res.items[0].content.replaceAll('\n', ''))
            }
        }
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido crear el recurso:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const discard = () => {
    sessionStore.setContent('one')
    router.push('/management/contents')
}

const getDensity = computed(() => (!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'))

const getFormatSection = (array) => {
    if (!array.some((item) => 'contenido' in item)) return array

    return array.map((item) => {
        return {
            nombre: item.seccion,
            descripcion: item.contenido,
        }
    })
}

const updateObjectText = (value, index, type) => {
    if (type === 'name') {
        boxes.value[index].name = value
        validateForm()
    }

    if (type === 'desc') {
        boxes.value[index].descripcion = value
    }
}
</script>

<template>
    <template v-if="!sectionIdContents.includes(resource_id)">
        <v-container fluid class="pa-0">
            <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Contenidos', 'Enunciado e instrucciones']" />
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
                                                @update:modelValue="updateText"
                                                hide-details
                                            ></v-text-field>
                                        </v-col>
                                    </v-row>

                                    <v-row class="mb-1 mt-5">
                                        <v-col class="py-0">
                                            <TextsTextSection style="font-weight: bold" class="mt-0">
                                                Descripción
                                            </TextsTextSection>
                                        </v-col>
                                    </v-row>
                                    <QuillEditor
                                        theme="snow"
                                        toolbar="essential"
                                        contentType="html"
                                        v-model:content="body"
                                        @ready="onEditorReady($event)"
                                        @textChange="validateForm()"
                                    />

                                    <v-col class="my-5 pa-0">
                                        <TextsTextSection style="font-weight: bold" class="mt-0"
                                            >¿Mostrar contenido?
                                        </TextsTextSection>
                                        <v-radio-group v-model="is_active" inline>
                                            <v-radio class="mr-5" label="Si" value="true" :color="'c_primary'"></v-radio>
                                            <v-radio label="No" value="" :color="'c_primary'"></v-radio>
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

    <template v-else-if="resource_id == 18">
        <v-container fluid class="pa-0">
            <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Contenidos', 'Enunciado e instrucciones']" />
            <CardsSection>
                <TransitionsSlideX>
                    <v-row justify="space-between">
                        <v-col sm="12">
                            <TextsTitleSection>Editar contenido</TextsTitleSection>

                            <v-form>
                                <div
                                    v-for="(box, index) in boxes"
                                    :key="index"
                                    style="
                                        margin-bottom: 10px;
                                        padding: 10px 0px;
                                        border: 1px solid rgb(204, 204, 204);
                                        border-radius: 10px;
                                        padding-left: 10px;
                                        padding-right: 10px;
                                    "
                                >
                                    <v-row class="mt-1">
                                        <v-col cols="auto" sm="12" md="12">
                                            <v-text-field
                                                class="text"
                                                :value="box.nombre"
                                                label="Título"
                                                variant="outlined"
                                                :density="getDensity"
                                                v-model="box.nombre"
                                                clear-icon="mdi:mdi-close"
                                                disabled
                                                hide-details
                                            ></v-text-field>
                                        </v-col>
                                    </v-row>

                                    <v-row class="mb-1 mt-5">
                                        <v-col class="py-0">
                                            <TextsTextSection style="font-weight: bold" class="mt-0">
                                                Descripción
                                            </TextsTextSection>
                                        </v-col>
                                    </v-row>

                                    <QuillEditor
                                        theme="snow"
                                        toolbar="essential"
                                        contentType="text"
                                        v-model:content="box.descripcion"
                                        @ready="onEditorReady($event)"
                                        @input="updateObjectText($event, index)"
                                        @textChange="validateForm()"
                                    />
                                </div>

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
                            </v-form>
                        </v-col>
                    </v-row>
                </TransitionsSlideX>
            </CardsSection>
        </v-container>
    </template>

    <template v-else>
        <v-container fluid class="pa-0">
            <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Contenidos', 'Enunciado e instrucciones']" />
            <CardsSection>
                <TransitionsSlideX>
                    <v-row justify="space-between">
                        <v-col sm="12">
                            <TextsTitleSection>Editar contenido</TextsTitleSection>

                            <v-form>
                                <v-row v-if="resource_id == 17" class="my-2">
                                    <v-col cols="auto" sm="12" md="12">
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
                                            hide-details
                                        ></v-text-field>
                                    </v-col>
                                </v-row>

                                <div
                                    v-for="(box, index) in boxes"
                                    :key="index"
                                    style="
                                        margin-bottom: 10px;
                                        padding: 10px 0px;
                                        border: 1px solid rgb(204, 204, 204);
                                        border-radius: 10px;
                                        padding-left: 10px;
                                        padding-right: 10px;
                                    "
                                >
                                    <v-row class="mt-1">
                                        <v-col cols="auto" sm="12" md="12">
                                            <v-text-field
                                                class="text"
                                                :value="box.nombre"
                                                label="Título"
                                                variant="outlined"
                                                :density="getDensity"
                                                v-model="box.nombre"
                                                clear-icon="mdi:mdi-close"
                                                @update:modelValue="(val) => updateObjectText(val, index, 'name')"
                                                hide-details
                                            ></v-text-field>
                                        </v-col>
                                    </v-row>

                                    <v-row class="mb-1 mt-5">
                                        <v-col class="py-0">
                                            <TextsTextSection style="font-weight: bold" class="mt-0">
                                                Descripción
                                            </TextsTextSection>
                                        </v-col>
                                    </v-row>

                                    <QuillEditor
                                        theme="snow"
                                        toolbar="essential"
                                        contentType="text"
                                        v-model:content="box.descripcion"
                                        @input="updateObjectText($event, index)"
                                        @ready="onEditorReady($event)"
                                        @textChange="validateForm()"
                                    />
                                </div>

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
