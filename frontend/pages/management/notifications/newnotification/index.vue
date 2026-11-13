<script setup>
import { safeRichText } from '~/helpers/richText'
import { QuillEditor } from '@vueup/vue-quill'
import '@vueup/vue-quill/dist/vue-quill.snow.css'
import { getProfilesService } from '~/services/users/getProfiles.service'
import { useSessionStore } from '~/stores/session.store'
import { getProfilesAdapter } from '~/adapters/users/getProfiles.adapter'
import { postUsersTypeService } from '~/services/users/postUsersType.service'
import { postNotificationsService } from '~/services/notifications/postNotifications.service'
import { sendNotificationsService } from '~/services/notifications/sendNotifications.service'
import { useRouter } from '#imports'
import { useAlertsStore } from '~/stores/alerts.store'
const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()
const router = useRouter()

const profile_list = ref([])
const formData = ref({})
const selectedProfiles = ref([])
const filteredUsers = ref([])
const myEditor = ref(null)
const subject = ref(null)
const body = ref(null)
const body_rich = ref(null)
const showModal = ref(false)
const validForm = ref(false)
let perfiles = ''
const [loadingItems, callToFetchItems] = useFetchAndLoad()

const notificationType = ref([
    { id: 0, name: 'Nivel Central' },
    { id: 1, name: 'Municipios' },
    { id: 2, name: 'Ambos' },
])

onBeforeMount(() => {
    if (!usePolicie('view_management') || blockedByMissingTeam(sessionStore.period)) router.push('/auth/access-denied')
})

const filterIdProfiles = (PerfilesId = []) => {
    let profiles = profile_list.value
    let selected = selectedProfiles.value
    for (let profile of profiles) {
        for (let select of selected) {
            if (profile.title == select) {
                PerfilesId.push(profile.value)
            }
        }
    }
    return PerfilesId
}

const reviewModal = () => {
    body_rich.value = myEditor.value.getHTML()
    showModal.value = true
    filteredUsers.value = []
    let PerfilesId = filterIdProfiles()
    const body_ = {
        perfiles: PerfilesId,
        nivel_notificacion: formData.value.nivel_notificacion,
    }
    const fetch = async () => await callToFetchItems(postUsersTypeService(body_))
    const success = (res) => {
        filteredUsers.value = res.Items
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido obtener a los usuario:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const createNotification = () => {
    showModal.value = false
    let recipients = filteredUsers.value
    const time_send = new Date().toISOString()
    const body_ = {
        body: myEditor.value.getHTML(),
        from_id: sessionStore.user.rut,
        recipients: recipients,
        send_date: time_send,
        subject: formData.value.subject,
        notification_level: formData.value.nivel_notificacion,
        is_active: true,
        profiles: selectedProfiles.value.toString(),
    }
    const fetch = async () => await callToFetchItems(postNotificationsService(body_))
    const success = (res) => {
        alertsStore.setAlert({
            type: 'success',
            text: 'Notificación creada exitosamente',
        })
        router.push('/management/notifications')
        // sendMessage()
    }
    const failed = (err) => {
        alertsStore.setAlert({
            type: 'failed',
            text: 'No se ha podido enviar la notificación',
        })
        // sendMessage()
        throw new Error('ERROR: No se han podido crear el usuario:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

// const sendMessage = () => {
//     const body_ = {
//         body: myEditor.value.getHTML(),
//         recipients: filteredUsers.value.map((item) => item.correo).filter((n) => n),
//         subject: formData.value.subject,
//     }
//     const fetch = async () => await callToFetchItems(sendNotificationsService(body_))
//     const success = (res) => {
//         router.push('/management/notifications')
//         sessionStore.setRoute('/management/notifications')
//         alertsStore.setAlert({
//             type: 'success',
//             text: 'Mensaje enviado exitosamente',
//         })
//     }
//     const failed = (err) => {
//         alertsStore.setAlert({
//             type: 'failed',
//             text: 'Error en la creacion del servicio',
//         })
//         throw 'ERROR: No se han podido enviar la notificacion:: ' + err
//     }
//     useAsync(fetch, success, failed, () => {})
// }

const descartarNotification = () => {
    router.push('/management/notifications')
}

const onEditorReady = (e) => {
    // e.container.querySelector('.ql-blank').innerHTML = body
}

const closeModal = () => {
    showModal.value = false
}

const setFormData = (name, value) => {
    try {
        if (name == 'rut') {
            formData.value.rut = value.split('-')[0]
            formData.value.digito_verificador = value.split('-')[1]
        } else if (name == 'nivel_notificacion') {
            formData.value[name] = notificationType.value.find((obj) => obj.name == value).id
        } else {
            formData.value[name] = value
        }
        validateForm()
    } catch (error) {
        validForm.value = false
    }
}

const getProfiles = () => {
    const fetch = async () => await callToFetchItems(getProfilesService())
    const success = (res) => {
        const data = getProfilesAdapter(res.Items)
        profile_list.value = data.map((obj) => ({
            title: obj.label,
            value: obj.profile_id,
        }))
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido obtener perfiles:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

onMounted(() => {
    getProfiles()
})

watch(
    () => body.value,
    (newbodyRich) => {
        validateForm()
    }
)

const validateForm = () => {
    setTimeout(() => {
        validForm.value = true
        let profiles = selectedProfiles.value.length
        let bodyRich = body.value == null ? 0 : body.value.length
        if (profiles == 0) validForm.value = false
        if (!Number.isInteger(formData.value.nivel_notificacion)) validForm.value = false
        if (!formData.value.subject) validForm.value = false
        if (!body.value) validForm.value = false
        if (bodyRich < 5) validForm.value = false
    }, 50)
}
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', 'Notificaciones', 'Crear notificación']" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row justify="space-between">
                    <v-col sm="12">
                        <v-form>
                            <TextsTitleSection>Crear notificación</TextsTitleSection>
                            <v-row class="my-0">
                                <v-col cols="auto" sm="12" md="12">
                                    <InputsMultipleSelect
                                        :name="'responsable'"
                                        :columnName="'value'"
                                        :columnValue="'title'"
                                        :items="profile_list"
                                        :label="'Selecciona perfil'"
                                        :event="validateForm"
                                        v-model="selectedProfiles"
                                        :labelBold="false"
                                    ></InputsMultipleSelect>
                                </v-col>
                            </v-row>

                            <v-row class="my-0">
                                <v-col cols="auto" sm="12" md="12">
                                    <InputsSelect
                                        :name="'nivel_notificacion'"
                                        :columnName="'id'"
                                        :columnValue="'name'"
                                        :items="notificationType"
                                        :label="'Instituciones a notificar'"
                                        :event="setFormData"
                                        :value="notificationType.find((obj) => obj.id == formData?.nivel_notificacion)?.name"
                                    ></InputsSelect>
                                </v-col>
                            </v-row>

                            <v-row class="my-0">
                                <v-col cols="auto" sm="12" md="12">
                                    <InputsText
                                        :name="'subject'"
                                        :label="'Asunto'"
                                        :event="setFormData"
                                        :value="formData?.subject"
                                    ></InputsText>
                                </v-col>
                            </v-row>
                            <TextsTextSection style="font-weight: bold; margin-bottom: 24px !important"
                                >Cuerpo de la notificación</TextsTextSection
                            >
                            <QuillEditor
                                ref="myEditor"
                                theme="snow"
                                toolbar="essential"
                                contentType="text"
                                v-model:content="body"
                                @ready="onEditorReady($event)"
                            />
                            <v-row
                                style="
                                    display: flex;
                                    justify-content: flex-end;
                                    padding: 0px 0px;
                                    margin: 24px 0px 0px 0px;
                                    gap: 10px;
                                "
                            >
                                <InputsBtnSecondary :event="descartarNotification">Descartar</InputsBtnSecondary>
                                <InputsBtnPrimaryDisabled v-if="!validForm">Revisar y enviar</InputsBtnPrimaryDisabled>
                                <InputsBtnPrimary :event="reviewModal" v-if="validForm">Revisar y enviar</InputsBtnPrimary>
                            </v-row>
                        </v-form>
                    </v-col>
                </v-row>
                <v-dialog v-model="showModal">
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
                                width: 800px;
                                padding: 18px 18px;
                                background-color: white;
                                box-shadow:
                                    0px 1.8860000371932983px 1.8860000371932983px 0px rgba(0, 0, 0, 0.3),
                                    0px 3.7720000743865967px 5.6579999923706055px 2.8289999961853027px rgba(0, 0, 0, 0.15);
                            "
                            class="flex flex-column justify-center"
                        >
                            <div
                                class="inline-flex justify-between"
                                style="border: #b3b3b3; margin-top: 0px; margin-bottom: 4px; padding: 3px 5px"
                            >
                                <TextsTitleSection> Detalles de la notificación </TextsTitleSection>
                                <img
                                    style="cursor: pointer"
                                    tabindex="0"
                                    role="button"
                                    @click="closeModal"
                                    @keydown.enter="closeModal"
                                    src="/img/close.svg"
                                    alt="Cerrar"
                                />
                            </div>
                            <div class="content">
                                <v-row style="margin: 0px">
                                    <strong> Enviado por: </strong>
                                    <div>
                                        {{ sessionStore.user.name }}
                                    </div>
                                </v-row>
                                <!-- <v-row style="margin:0px">
                                    <strong> Perfiles: </strong>
                                    <div>
                                        {{ selectedProfiles.join('/') }}
                                    </div>
                                </v-row> -->
                                <v-row style="margin: 0px">
                                    <strong> Instituciones a notificar: </strong>
                                    <div>
                                        {{
                                            notificationType.filter(
                                                (notification) => notification.id == formData.nivel_notificacion
                                            )[0].name
                                        }}
                                    </div>
                                </v-row>
                                <v-row style="margin: 0px">
                                    <strong> Destinatarios: </strong>
                                </v-row>
                                <v-row style="height: 5rem; overflow-y: auto">
                                    <v-row style="margin-left: 15px; margin-top: 0px; margin-bottom: 5px">
                                        <div
                                            v-for="item in filteredUsers"
                                            style="display: flex; flex-wrap: wrap; flex-direction: row; gap: 4px"
                                        >
                                            <p style="font-weight: 500">{{ item.nombres }}</p>
                                            <p style="color: #6e757c">&lt{{ item.correo }}&gt</p>
                                            ,
                                        </div>
                                    </v-row>
                                </v-row>
                                <v-row style="margin: 0px; margin-top: 5px">
                                    <strong> Asunto: </strong>
                                </v-row>
                                <v-row style="margin: 0px">
                                    <div
                                        style="
                                            height: 40px;
                                            padding: 8px 12px;
                                            background-color: #e6e6e6;
                                            width: 100%;
                                            color: #999999;
                                        "
                                    >
                                        {{ formData.subject }}
                                    </div>
                                </v-row>
                                <v-row style="margin: 0px">
                                    <strong> Cuerpo del mensaje: </strong>
                                </v-row>
                                <v-row style="margin: 0px">
                                    <div
                                        v-html="safeRichText(body_rich)"
                                        style="
                                            height: auto;
                                            min-height: 150px;
                                            border: 1px solid black;
                                            width: 100%;
                                            padding: 8px;
                                        "
                                    ></div>
                                </v-row>
                            </div>
                            <div class="inline-flex" style="justify-content: flex-end">
                                <div class="inline-flex" style="padding: 3px 5px">
                                    <InputsBtnPrimaryDisabled v-if="!validForm">Enviar</InputsBtnPrimaryDisabled>
                                    <InputsBtnPrimary v-if="validForm" :event="() => createNotification()">
                                        Enviar
                                    </InputsBtnPrimary>
                                </div>
                            </div>
                        </div>
                    </div>
                </v-dialog>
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

.content {
    display: flex;
    flex-direction: column;
    gap: 2px;
    padding: 3px 5px;
}
</style>
