<script setup>
import { safeRichText } from '~/helpers/richText'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { getNotificationsByIdService } from '~/services/notifications/notification.service'
import { getUsersService } from '~/services/users/getUsers.service'
import { getProfilesService } from '~/services/users/getProfiles.service'

/** variables reactivas */
const showModal = ref(false)
const showLoader = ref(false)

const users = ref(null)
const profiles = ref(null)

const selectedProfiles = ref([])
const subject = ref({})
const filteredUsers = ref([])
const body = ref(null)
const sendBy = ref(null)
const recipients = ref(null)
const senddate = ref(null)
const [loadingDeleteUser, callToFetchDeleteUser] = useFetchAndLoad()

const props = defineProps({
    item: { type: Object },
})

const editItem = () => {
    showLoader.value = true
    getProfiles()
}

const closeModal = () => {
    showModal.value = false
}

const getNotification = () => {
    const fetch = async () => await callToFetchDeleteUser(getNotificationsByIdService(props.item.id))
    const success = (notifications) => {
        /** get emisor  */
        const transmitter = users.value.filter((user) => user.rut == notifications.from_id)

        sendBy.value = `${transmitter[0]?.nombres} ${transmitter[0]?.apellidos}`
        body.value = notifications.body
        subject.value = notifications.subject
        senddate.value = notifications.send_date
        recipients.value = notifications.recipients

        const profilesMap = profiles.value
            .filter((profile) => notifications.recipients.map((notifications) => notifications.recipient_id).includes(profile.id))
            .map((profile) => profile.etiqueta)

        selectedProfiles.value = profilesMap

        const emailMap = users.value
            .filter((item) => profilesMap.includes(item.perfil_etiqueta))
            .map((item) => ({ nombres: item.nombres, correo: item.correo }))

        filteredUsers.value = emailMap

        /** turn off loader and show modal */
        showLoader.value = false
        showModal.value = true
    }
    const failed = (err) => {
        throw new Error('No se ha podido obtener la notificacion:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const getUsers = () => {
    const fetch = async () => await callToFetchDeleteUser(getUsersService())
    const success = (res) => {
        users.value = res.Items

        getNotification()
    }
    const failed = (err) => {
        throw new Error('No se ha podido obtener la notificacion:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const getProfiles = () => {
    const fetch = async () => await callToFetchDeleteUser(getProfilesService())
    const success = (res) => {
        profiles.value = res.Items
        getUsers()
    }
    const failed = (err) => {
        throw new Error('No se ha podido obtener la notificacion:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <v-row :style="'min-width: 70px'">
        <v-col>
            <div class="inline-flex items-center">
                <v-progress-circular v-if="showLoader" color="c_primary" indeterminate></v-progress-circular>

                <InputsBtnTerciaryIcon
                    v-if="!showLoader"
                    :loading="false"
                    :disabled="false"
                    :icon="'mdi:text-box-search-outline'"
                    :event="editItem"
                    :size="'x-small'"
                />
            </div>
        </v-col>
    </v-row>

    <!-- Dialog -->
    <template>
        <div class="text-center pa-4">
            <v-dialog v-model="showModal" max-width="800">
                <v-card class="pa-8">
                    <v-row>
                        <v-col>
                            <TextsTitleSection> Detalles de la notificación </TextsTitleSection>
                        </v-col>
                    </v-row>

                    <v-row>
                        <v-col cols="12">
                            <v-divider></v-divider>
                        </v-col>
                        <v-col>
                            <strong>Enviado por:</strong> <span>{{ sendBy }}</span>
                        </v-col>
                    </v-row>

                    <v-row>
                        <v-col cols="12">
                            <strong>Destinatarios:</strong>
                        </v-col>
                        <v-col>
                            <div class="container-html">
                                <div v-for="(recipient, index) in recipients" :key="index">
                                    <strong>{{ recipient.nombres }}</strong>
                                    <span style="color: #6e757c">&lt{{ recipient.correo }}&gt</span>,
                                </div>
                            </div>
                        </v-col>
                    </v-row>

                    <v-row>
                        <v-col cols="12">
                            <strong>Asunto:</strong>
                        </v-col>
                        <v-col cols="12">
                            <v-text-field :label="subject" variant="outlined" disabled></v-text-field>
                        </v-col>
                    </v-row>

                    <v-row>
                        <v-col cols="12">
                            <strong>Mensaje:</strong>
                        </v-col>
                        <v-col cols="12">
                            <div class="container-html" v-html="safeRichText(body)"></div>
                        </v-col>

                        <v-col cols="12">
                            <v-divider></v-divider>
                        </v-col>
                    </v-row>

                    <v-row>
                        <v-col class="button-footer">
                            <InputsBtnPrimary :event="closeModal"> Cerrar </InputsBtnPrimary>
                        </v-col>
                    </v-row>
                </v-card>
            </v-dialog>
        </div>
    </template>
</template>

<style lang="scss">
@use './settings';

.ql-container {
    min-height: 150px;
    height: auto;
}

.content {
    display: flex;
    flex-direction: column;
    gap: 4px;
    padding: 3px 5px;
}

.container-html {
    height: auto;
    min-height: 150px;
    border: 1px solid black;
    width: 100%;
    padding: 8px;

    div {
        float: inline-start;
    }
}

.button-footer {
    float: inline-end;
}
</style>
