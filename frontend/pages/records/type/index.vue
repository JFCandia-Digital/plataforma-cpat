<script setup>
import { Icon } from '@iconify/vue'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { setRecordAnswerService } from '~/services/records/setRecordAnswer.service'
import { useAsync } from '~/composables/useAsync'
import { setTypeRecordService } from '~/services/records/setTypeRecord.service'
import { createRecordService } from '~/services/records/createRecord.service'
import { useSessionStore } from '~/stores/session.store'
import { useRecordStore } from '~/stores/record.store'
import { useAlertsStore } from '~/stores/alerts.store'
import { useRouter } from '#imports'
import { getInstructionsByIdService } from '~/services/contents/getInstructionsById.service'
import { getInstitutionsService } from '~/services/users/getInstitutions.service'

const showDialog = ref(false)
const sessionStore = useSessionStore()
const recordStore = useRecordStore()
const alertsStore = useAlertsStore()
const router = useRouter()
const type = ref(false)
const isDisabled = ref(false)
const profile_id = ref(sessionStore.profile.oae_id)
const nameOae = ref('')
const newRecordOptions = ref([
    {
        id: 1,
        value: 'PA',
        short_label: 'PA no trámite',
        label: '',
        description: '',
    },
    {
        id: 2,
        value: 'PT',
        short_label: 'PA trámite',
        label: '',
        description: '',
    },
    {
        id: 3,
        value: 'TR',
        short_label: 'Trámite',
        label: '',
        description: '',
    },
])

onBeforeMount(() => {
    if (!(usePolicie('view_records') || usePolicie('edit_records')) || blockedByMissingTeam(sessionStore.period))
        router.push('/auth/access-denied')
    getTexts()
})

onMounted(() => {
    if (!recordStore.info.new_record) {
        if (!recordStore.info.code || recordStore.info.code == '--') {
        }
    }

    let urlParams = new URLSearchParams(window.location.search)
    if (urlParams.has('code')) {
        profile_id.value = urlParams.get('code')
        getData()
    }
})

const [loadingGetOaes, callToFetchGetOae] = useFetchAndLoad()
const getData = () => {
    const fetch = async () => await callToFetchGetOae(getInstitutionsService())
    const success = (res) => {
        const data = res.Items
        nameOae.value = data.find((obj) => obj.id == profile_id.value)?.descripcion
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido obtener las instituciones:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const [loadingGetText, callToFetchGetText] = useFetchAndLoad()
const getTexts = () => {
    const fetch = async () => await callToFetchGetText(getInstructionsByIdService(16))
    const success = (res) => {
        if (res?.items?.[0]?.content) {
            const data = JSON.parse(String(res.items[0].content).replaceAll('\n', ''))

            const newObject = newRecordOptions.value.map((item, index) => {
                return {
                    ...item,
                    description: data[index].descripcion,
                    label: data[index].nombre,
                }
            })

            newRecordOptions.value = newObject
        }
    }
    const failed = (err) => {
        throw new Error('ERROR: No se han podido obtener las instituciones:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const getRecordOptions = () => {
    if (recordStore.info.new_record) {
        return newRecordOptions.value
    } else {
        return newRecordOptions.value.filter((obj) => obj.value != recordStore.info.type_record)
    }
}

const setTypeRecord = (name, value) => {
    type.value = value
}

const saveTypeRecord = () => {
    recordStore.info.new_record ? createTypeRecord() : changeTypeRecord()
}

const [loadingCreateRecord, callToFetchCreateRecord] = useFetchAndLoad()
const createTypeRecord = () => {
    isDisabled.value = true
    const fetch = async () =>
        await callToFetchCreateRecord(createRecordService(nameRecord.value, type.value, profile_id.value, sessionStore.user.rut))
    const success = (res) => {
        recordStore.setInfo({
            id: res.id,
            code: '--',
            tipo_procedimiento: type.value,
            tipo_procedimiento_label: newRecordOptions.value.filter((obj) => obj.value == type.value).short_label,
            update_at: new Date(),
            created_At: new Date(),
            new_record: true,
            state: 'Pendiente',
            edicion_tipo_pa_habilitada: true,
            loading: true,
        })
        saveAnswers(res.id)
    }
    const failed = (err) => {
        alertsStore.setAlert({
            type: 'failed',
            text: setResponse(err),
        })
        window.setTimeout(() => {
            isDisabled.value = false
        }, 1000)
        throw new Error('No se ha podido crear el tipo de registro:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const [loadingChangeTypeRecord, callToFetchChangeTypeRecord] = useFetchAndLoad()

const changeTypeRecord = () => {
    isDisabled.value = true
    const isLvl4 = getLevelPA()
    if (isLvl4 && type.value == 'PA') {
        showDialog.value = true
        return false
    }
    showDialog.value = false

    initChangeTypeRecord()
}

const setResponse = (err) => {
    let msj = 'Ha ocurrido un error al crear el registro'
    switch (err?.response?.status) {
        case 422:
            let response = err.response.data.message
            let arr = response.split('Entity: ')
            let str = arr[1]
            const charMap = { "'": '"' }
            let res = str.split('').reduce((acc, char) => acc + (charMap[char] || char), '')
            if (JSON.parse(res)) {
                let resp = msj
                let tipo = {
                    nombre_proceso_administrativo: 'Debe ingresar el nombre del registro',
                    tipo_procedimiento: 'Debe seleccionar el tipo de registro',
                }
                let json = JSON.parse(res)
                for (var k in json) {
                    resp = tipo[k]
                }
                msj = resp || msj
            }
            break
        default:
            // Si el API no manda `message` (p. ej. 403 de caracterización o 500 en texto plano), se usa el mensaje genérico.
            msj = err?.response?.data?.message || msj
            break
    }
    return msj
}

const initChangeTypeRecord = () => {
    const fetch = async () =>
        await callToFetchChangeTypeRecord(
            setTypeRecordService(type.value, profile_id.value, recordStore.info.id, sessionStore.user.rut)
        )

    const success = (res) => {
        recordStore.setInfo({
            ...recordStore.info,
            tipo_procedimiento: type.value,
            tipo_procedimiento_label: newRecordOptions.value.filter((obj) => obj.value == type.value).short_label,
            loading: true,
        })
        router.push('/records/form/' + recordStore.info.id)
        sessionStore.setRoute('/records/form/')
        alertsStore.setAlert({
            type: 'success',
            text: 'El tipo de registro se ha modificado exitosamente',
        })
        window.setTimeout(() => {
            isDisabled.value = false
        }, 30000)
    }
    const failed = (err) => {
        alertsStore.setAlert({
            type: 'failed',
            text: setResponse(err),
        })
        window.setTimeout(() => {
            isDisabled.value = false
        }, 1000)
        throw new Error('No se han podido cambiar el tipo de registro:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const nameRecord = ref(null)
const setNameRecord = (name, value) => {
    nameRecord.value = value
}

const getLevelPA = () => {
    const answer = recordStore.answers.find((item) => item.id_pregunta == 23)
    if (!!answer) {
        return answer.metadata.texto_libre == 'Nivel 4'
    }
    return false
}

const [loadingSave, callToFetchSave] = useFetchAndLoad()
const saveAnswers = (ca_id) => {
    const answer = [
        {
            id_pregunta: 2,
            indice: 1,
            tipo_respuesta_render: 'text',
            rut_creador: sessionStore.user.rut,
            metadata: {
                id_alternativas_escogidas: [],
                texto_libre: nameRecord.value,
            },
        },
    ]
    const fetch = async () =>
        await callToFetchSave(setRecordAnswerService(ca_id, answer, 0, profile_id.value, sessionStore.user.rut))
    const success = (res) => {
        recordStore.saveAnswers()
        alertsStore.setAlert({
            type: 'success',
            text: 'El registro se ha creado exitosamente',
        })
        window.setTimeout(() => {
            isDisabled.value = false
        }, 30000)
        router.push('/records/form/' + ca_id)
        sessionStore.setRoute('/records')
    }
    const failed = (err) => {
        alertsStore.setAlert({
            type: 'failed',
            text: setResponse(err),
        })
        window.setTimeout(() => {
            isDisabled.value = false
        }, 1000)
        throw new Error('ERROR: Error al guardar las respuestas:: ' + err)
    }
    useAsync(fetch, success, failed, () => {})
}

const cancel = () => {
    router.push('/records/form/' + recordStore.info.id)
    sessionStore.setRoute('/records/form/')
}
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Nómina de procedimientos y tramitaciones', 'Tipo']" />
        <v-dialog v-model="showDialog" width="600">
            <template v-slot:activator="{ props }">
                <CardsSection>
                    <TransitionsSlideX>
                        <v-row justify="space-between">
                            <v-col sm="12">
                                <TextsTitleSection
                                    >{{
                                        recordStore.info.new_record
                                            ? '¿Qué tipo de registro quieres crear?'
                                            : '¿A qué tipo de registro quieres cambiar?'
                                    }}
                                </TextsTitleSection>
                                <TextsTextSection class="mt-5">
                                    Según el tipo de registro (procedimiento administrativo o trámite) se desplegarán diversas
                                    preguntas de caracterización
                                </TextsTextSection>
                            </v-col>
                        </v-row>

                        <v-row>
                            <v-col class="pt-7 pb-3">
                                <InputsRadioButtonCard
                                    v-if="!loadingGetText"
                                    :name="'type_record'"
                                    :label="''"
                                    :event="setTypeRecord"
                                    :columnName="'label'"
                                    :columnValue="'value'"
                                    :columnDesc="'description'"
                                    :items="getRecordOptions()"
                                ></InputsRadioButtonCard>

                                <InputsText
                                    v-if="profile_id !== sessionStore.profile.oae_id"
                                    label="Nombre de insitución"
                                    class="ml-2 pr-2"
                                    :fetched-value="nameOae"
                                    :value="nameOae"
                                    :disabled="false"
                                >
                                </InputsText>

                                <InputsText
                                    v-if="recordStore.info.new_record"
                                    class="ml-2 pr-2"
                                    :name="'name'"
                                    :label="'Nombre'"
                                    :event="setNameRecord"
                                    :value="nameRecord"
                                ></InputsText>
                            </v-col>
                        </v-row>
                        <v-row justify="space-between">
                            <v-col cols="auto"></v-col>
                            <v-col cols="auto" align-self="end" class="inline-flex gap-10">
                                <InputsBtnSecondary :event="cancel" v-show="!recordStore.info.new_record"
                                    >Cancelar
                                </InputsBtnSecondary>
                                <InputsBtnPrimary
                                    v-if="recordStore.info.new_record && type && nameRecord"
                                    :loading="loadingCreateRecord || loadingChangeTypeRecord"
                                    :style="'height: 40px'"
                                    :disabled="isDisabled"
                                    :event="saveTypeRecord"
                                    rounded="0"
                                    color="c_primary"
                                >
                                    Continuar
                                </InputsBtnPrimary>
                                <InputsBtnPrimaryDisabled
                                    v-if="recordStore.info.new_record && !(type && nameRecord)"
                                    :loading="loadingCreateRecord || loadingChangeTypeRecord"
                                    :style="'height: 40px'"
                                    :disabled="isDisabled"
                                    :event="saveTypeRecord"
                                    rounded="0"
                                    color="c_primary"
                                >
                                    Continuar
                                </InputsBtnPrimaryDisabled>

                                <InputsBtnPrimary
                                    v-if="!recordStore.info.new_record"
                                    :disabled="isDisabled"
                                    :loading="loadingCreateRecord || loadingChangeTypeRecord"
                                    :style="'height: 40px'"
                                    :event="saveTypeRecord"
                                    rounded="0"
                                    color="c_primary"
                                >
                                    Continuar
                                </InputsBtnPrimary>
                            </v-col>
                        </v-row>
                    </TransitionsSlideX>
                </CardsSection>
            </template>
            <v-card class="py-2 text-text">
                <v-card-text class="my-8 w-100">
                    Un procedimiento de función común no debe indicarse en nivel 4 de digitalización, por favor cambia el nivel a
                    3 o 5 según corresponda antes de hacer el cambio en el tipo de registro.
                </v-card-text>
                <v-card-actions>
                    <v-spacer></v-spacer>
                    <InputsBtnPrimary class="px-4" :event="() => (showDialog = false)"> Aceptar</InputsBtnPrimary>
                </v-card-actions>
            </v-card>
        </v-dialog>
    </v-container>
</template>
