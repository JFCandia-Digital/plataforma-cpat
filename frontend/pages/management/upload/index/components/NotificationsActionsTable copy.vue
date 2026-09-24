<script setup>
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { getNotificationsByIdService } from '~/services/notifications/getNotificationsById.service'
import { getUsersService } from '~/services/users/getUsers.service'
import { getProfilesService } from '~/services/users/getProfiles.service'

const showModal = ref(false)
const users = ref(null)
const profiles = ref(null)

const selectedProfiles = ref([])
const formData = ref({})
const filteredUsers = ref([])
const body = ref(null)
const sendBy = ref(null)
const senddate = ref(null)
const [loadingDeleteUser, callToFetchDeleteUser] = useFetchAndLoad()

const props = defineProps({
    item: { type: Object },
})

const editItem = () => {
    showModal.value = true
    getProfiles()
}

const closeModal = () => {
    showModal.value = false
}

const getNotification = () => {
    const fetch = async () => await callToFetchDeleteUser(getNotificationsByIdService(props.item.id))
    const success = (res) => {
        const emiter = users.value.filter((item) => item.rut == res.items[0].from_id)

        sendBy.value = emiter[0]?.nombres + ' ' + emiter[0]?.apellidos
        body.value = res.items[0].body
        formData.value.subject = res.items[0].subject
        senddate.value = res.items[0].send_date

        const prof = profiles.value
            .filter((item) => res.items[0].recipients.map((item) => item.recipient_id).includes(item.id))
            .map((item) => item.etiqueta)

        selectedProfiles.value = prof

        const corr = users.value
            .filter((item) => prof.includes(item.perfil_etiqueta))
            .map((item) => ({ nombres: item.nombres, correo: item.correo }))

        filteredUsers.value = corr
    }
    const failed = (err) => {
        throw 'No se ha podido obtener la notificacion:: ' + err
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
        throw 'No se ha podido obtener la notificacion:: ' + err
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
        throw 'No se ha podido obtener la notificacion:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <v-row :style="'min-width: 70px'">
        <v-col>
            <div class="inline-flex items-center">
                <InputsBtnTerciaryIcon
                    :loading="false"
                    :disabled="false"
                    :icon="'mdi:pencil-outline'"
                    :event="editItem"
                    :size="'x-small'"
                />
            </div>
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
                    box-shadow: 0px 1.8860000371932983px 1.8860000371932983px 0px rgba(0, 0, 0, 0.3),
                        0px 3.7720000743865967px 5.6579999923706055px 2.8289999961853027px rgba(0, 0, 0, 0.15);
                "
                class="flex flex-column justify-center"
            >
                <div
                    class="inline-flex justify-between"
                    style="border: #b3b3b3; margin-top: 0px; margin-bottom: 4px; padding: 3px 5px"
                >
                    <TextsTitleSection> Detalles de la notificación </TextsTitleSection>
                    <img style="cursor: pointer" @click="closeModal" src="/img/close.svg" alt="close-icon" />
                </div>
                <div class="content">
                    <v-row>
                        <strong> Enviado por: </strong>
                        <div>
                            {{ sendBy }}
                        </div>
                    </v-row>
                    <v-row>
                        <strong> Perfiles: </strong>
                        <div>
                            {{ selectedProfiles.join('/') }}
                        </div>
                    </v-row>
                    <v-row>
                        <strong> Destinatarios: </strong>
                    </v-row>
                    <v-row>
                        <div
                            v-for="item in filteredUsers"
                            style="display: flex; flex-wrap: wrap; flex-direction: row; gap: 4px"
                        >
                            <p style="font-weight: 500">{{ item.nombres }}</p>
                            <p style="color: #6e757c">&lt{{ item.correo }}&gt</p>
                            ,
                        </div>
                    </v-row>
                    <v-row>
                        <strong> Asunto: </strong>
                    </v-row>
                    <v-row>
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
                    <v-row>
                        <strong> Cuerpo del mensaje: </strong>
                    </v-row>
                    <v-row>
                        <div
                            style="height: auto; min-height: 150px; border: 1px solid black; width: 100%; padding: 8px"
                        >
                            {{ body }}
                        </div>
                    </v-row>
                </div>
                <div class="inline-flex" style="justify-content: flex-end">
                    <div class="inline-flex" style="padding: 3px 5px">
                        <InputsBtnPrimary :event="closeModal"> Cerrar </InputsBtnPrimary>
                    </div>
                </div>
            </div>
        </div>
    </v-dialog>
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
    gap: 2px;
    padding: 3px 5px;
}


</style>
