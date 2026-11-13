<script setup>
import { onBeforeMount, onMounted, ref } from 'vue'
import { useRouter } from '#imports'
import { safeRichText } from '~/helpers/richText'
import { useFetchAndLoad } from '~/composables/useFetchAndLoad'
import { useAsync } from '~/composables/useAsync'
import { usePolicie, blockedByMissingTeam } from '~/composables/usePolicie'
import { useAlertsStore } from '~/stores/alerts.store'
import { useSessionStore } from '~/stores/session.store'
import { getContent } from '~~/services/content/content.service'

/**
 * Página de gestión que lanza una tarea en segundo plano y muestra su avance
 * (actualización CTD, códigos, etapas de notificación).
 */
const props = defineProps({
    // id del texto de ayuda (contenidos/ayuda/<id>) que encabeza la página
    helpId: { type: Number, required: true },
    breadcrumb: { type: String, required: true },
    buttonLabel: { type: String, required: true },
    // (oae_id, rut, profile_id) => service que encola la tarea y responde { tarea_id }
    startService: { type: Function, required: true },
    // (oae_id, rut, profile_id, tarea_id) => service que responde { estado, avance }
    statusService: { type: Function, required: true },
    // Texto de la alerta si falla el inicio o el seguimiento
    errorText: { type: String, required: true },
})

const router = useRouter()
const sessionStore = useSessionStore()
const alertsStore = useAlertsStore()

const content = ref({ title: '', content: '' })
const taskId = ref(null)
const isDisabled = ref(false)
const progress = ref(null)

onBeforeMount(() => {
    if (!usePolicie('view_management') || blockedByMissingTeam(sessionStore.period)) router.push('/auth/access-denied')
})

onMounted(async () => {
    content.value = await getContent(props.helpId)
})

const sessionArgs = () => [sessionStore.profile.oae_id, sessionStore.user.rut, sessionStore.profile?.profile?.profile_id]

const onTaskError = (err) => {
    isDisabled.value = false
    alertsStore.setAlert({ type: 'failed', text: props.errorText })
    throw new Error(`ERROR: ${props.errorText}:: ` + err)
}

const [, callToFetch] = useFetchAndLoad()

const startTask = () => {
    isDisabled.value = true
    const fetch = async () => await callToFetch(props.startService(...sessionArgs()))
    const success = (data) => {
        taskId.value = data.tarea_id
        getStatus()
    }
    useAsync(fetch, success, onTaskError, () => {})
}

const getStatus = () => {
    const fetch = async () => await callToFetch(props.statusService(...sessionArgs(), taskId.value))
    const success = (data) => {
        if (data.estado == 'Finalizado') {
            isDisabled.value = false
            progress.value = 100
            alertsStore.setAlert({ type: 'success', text: 'Actualizando registros' })
        } else {
            progress.value = data.avance
            setTimeout(getStatus, 2000)
        }
    }
    useAsync(fetch, success, onTaskError, () => {})
}
</script>

<template>
    <v-container fluid class="pa-0">
        <UtilsUtilityBar :items="['Inicio', 'Gestión', breadcrumb]" />
        <CardsSection>
            <TransitionsSlideX>
                <v-row class="ma-0" justify="space-between">
                    <v-col class="pa-0">
                        <TextsTitleSection v-show="content.title">{{ content.title }} </TextsTitleSection>
                        <TextsTextSection v-show="content.content" class="my-5">
                            <span v-html="safeRichText(content.content)"></span>
                        </TextsTextSection>
                        <InputsBtnPrimary :disabled="isDisabled" :icon="'material-symbols:download-sharp'" :event="startTask">
                            {{ buttonLabel }}
                        </InputsBtnPrimary>
                    </v-col>
                </v-row>
                <div v-show="progress !== null" class="flex flex-column" style="padding: 20px 00px">
                    <div
                        :style="{
                            width: `${progress}%`,
                            transition: 'width .6s ease-in-out',
                            height: '3px',
                            backgroundColor: '#0F69c4',
                        }"
                    ></div>
                    <TextsTextSection v-if="progress !== 100" style="font-size: 12px"
                        >Ejecutando {{ progress?.toFixed(2) }}%
                    </TextsTextSection>
                    <TextsTextSection v-else style="font-size: 12px"
                        >Proceso finalizado {{ progress?.toFixed(2) }}%
                    </TextsTextSection>
                </div>
            </TransitionsSlideX>
        </CardsSection>
    </v-container>
</template>
