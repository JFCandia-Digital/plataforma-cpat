<script setup>
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { putProfileService } from '~/services/users/putProfile.service'
import { useAlertsStore } from '~/stores/alerts.store'
const alertsStore = useAlertsStore()
const editProfileDialog = ref(false)
const policies = ref([])

const props = defineProps({
    item: { type: Object },
    reloadTable: { type: Function },
})

const editItem = () => {
    editProfileDialog.value = true
    policies.value = props.item.policies
}

const [loading, callToFetch] = useFetchAndLoad()
const editProfile = () => {
    const fetch = async () => await callToFetch(putProfileService(props.item.profile_id, policies.value))
    const success = (res) => {
        editProfileDialog.value = false
        props.reloadTable()
        alertsStore.setAlert({
            type: 'success',
            text: 'El perfil se ha actualizado exitosamente',
        })
    }
    const failed = (err) => {
        alertsStore.setAlert({
            type: 'failed',
            text: 'Ha habido un error al actualizar el perfil',
        })
        throw 'No se ha podido editar el perfil:: ' + err
    }
    useAsync(fetch, success, failed, () => {})
}
</script>

<template>
    <v-row :style="'min-width: 100px;'">
        <v-col class="inline-flex items-center justify-center">
            <div class="inline-flex items-center">
                <v-dialog v-model="editProfileDialog" width="700">
                    <template v-slot:activator="{ props }">
                        <InputsBtnTerciaryIcon
                            :icon="'mdi:pencil-outline'"
                            :loading="editProfileDialog"
                            :disabled="editProfileDialog"
                            :event="editItem"
                            :size="'x-small'"
                        />
                    </template>
                    <v-card class="py-2 text-text">
                        <v-card-text :style="'font-size: 18px !important; font-weight: 500;'">
                            Editar permisos <u>{{ props.item.label }}</u>
                        </v-card-text>
                        <v-divider></v-divider>
                        <div class="inline-flex items-center header px-5 my-5">
                            <div style="width: 250px">Permisos</div>
                            <div class="item">Ver</div>
                            <div class="item">Agregar</div>
                            <div class="item">Editar</div>
                            <div class="item">Borrar</div>
                            <div class="item">Eliminar</div>
                           
                            <div class="item">Descargar</div>
                        </div>
                        <div class="body-dialog">
                            <div v-for="item in policies" class="flex px-5">
                                <div class="inline-flex items-center">
                                    <div style="width: 250px">{{ item.domain }}</div>
                                    <v-checkbox
                                        v-show="item.view !== null"
                                        class="item"
                                        color="c_primary"
                                        v-model="item.view"
                                        hide-details
                                    ></v-checkbox>
                                    <div style="width: 79px" v-show="item.view === null"></div>
                                    <v-checkbox
                                        v-show="item.create !== null"
                                        class="item"
                                        color="c_primary"
                                        v-model="item.create"
                                        hide-details
                                    ></v-checkbox>
                                    <div style="width: 79px" v-show="item.create === null"></div>
                                    <v-checkbox
                                        v-show="item.edit !== null"
                                        class="item"
                                        color="c_primary"
                                        v-model="item.edit"
                                        hide-details
                                    ></v-checkbox>
                                    <div style="width: 79px" v-show="item.edit === null"></div>
                                    <v-checkbox
                                        v-show="item.soft_delete !== null"
                                        class="item"
                                        color="c_primary"
                                        v-model="item.soft_delete"
                                        hide-details
                                    ></v-checkbox>
                                    <div style="width: 79px" v-show="item.soft_delete === null"></div>
                                    <v-checkbox
                                        v-show="item.delete !== null"
                                        class="item"
                                        color="c_primary"
                                        v-model="item.delete"
                                        hide-details
                                    ></v-checkbox>
                                    <div style="width: 79px" v-show="item.delete === null"></div>
                                   
                                    <v-checkbox
                                        v-show="item.download !== null"
                                        class="item"
                                        color="c_primary"
                                        v-model="item.download"
                                        hide-details
                                    ></v-checkbox>
                                    <div style="width: 79px" v-show="item.download === null"></div>
                                </div>
                            </div>
                        </div>
                        <v-card-actions class="my-2">
                            <v-spacer></v-spacer>
                            <InputsBtnSecondary class="px-4" :event="() => (editProfileDialog = false)">
                                Cancelar
                            </InputsBtnSecondary>
                            <InputsBtnPrimary class="px-4" :event="editProfile">Guardar</InputsBtnPrimary>
                        </v-card-actions>
                    </v-card>
                </v-dialog>
            </div>
        </v-col>
    </v-row>
</template>

<style lang="scss">
@use './settings';

.header {
    margin: 0 10px;
    font-weight: 500;
    font-size: 14px;
}

.item {
    display: inline-flex;
    justify-content: center;
    align-items: center;
    width: 80px;
}

.body-dialog::-webkit-scrollbar {
    background-color: transparent !important;
    width: 6px !important;
}

.body-dialog::-webkit-scrollbar-thumb {
    background-color: #999 !important;
    border-radius: 5px;
}

.body-dialog {
    margin: 0 10px 10px;
    max-height: 400px;
    overflow-y: scroll;
    overflow-x: hidden;
}
</style>
