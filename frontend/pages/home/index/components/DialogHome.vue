<template>
    <v-dialog :model-value="dialog" max-width="560px">
        <v-card class="py-3 px-5">
            <v-card-title class="d-flex justify-between px-0" style="border-bottom: 1px solid #b3b3b3">
                <v-card-text class="px-0 pt-0" :style="'font-size: 18px !important; font-weight: 500;'"
                    >¿Dónde empezar?</v-card-text
                >
                <v-icon
                    size="small"
                    @click="
                        () => {
                            emit('closeModal')
                            oneCTD = false
                        }
                    "
                    icon="mdi:mdi-close"
                    color="text-title"
                ></v-icon>
            </v-card-title>
            <v-card-text />
            <div class="mx-0">
                <TextsTextSection style="font-size: 14px; font-weight: 400; color: var(--darkText)"
                    >Crear equipo de trabajo</TextsTextSection
                >
                <TextsTextSection class="my-4" style="font-size: 14px; font-weight: 400; color: var(--darkText)">
                    Para comenzar a trabajar en CPAT debes crear a tu equipo de trabajo, el cual podrá estar compuesto por los
                    siguientes perfiles:
                </TextsTextSection>
                <ul class="ml-5">
                    <li class="my-3" style="font-size: 14px; font-weight: 400; color: var(--darkText)">
                        <TextsTextSection>
                            Autoridad institucional: Este perfil recae en tu jefe de servicio, Director (a) u otro según
                            corresponda. Sólo cuando crees el perfil se desplegarán las otras secciones de la plataforma CPAT. Es
                            importante que no indiques un rol suplente, sólo debe figurar tu autoridad en este perfil, ya que será
                            quien valide la información de la institución.
                        </TextsTextSection>
                    </li>
                    <li class="my-3" style="font-size: 14px; font-weight: 400; color: var(--darkText)">
                        <TextsTextSection>
                            Editores: Puedes ingresar 1 o más editores, quienes serán tus colaboradores en la edición de
                            información de la nómina de procedimientos administrativos y tramitaciones de tu institución.
                        </TextsTextSection>
                    </li>
                    <li class="my-3" style="font-size: 14px; font-weight: 400; color: var(--darkText)">
                        <TextsTextSection>
                            Invitado (a): Puedes ingresar 1 o más invitados, quienes sólo podrán visualizar la nómina de
                            procedimientos administrativos y tramitaciones de tu institución.
                        </TextsTextSection>
                    </li>
                </ul>
            </div>
            <v-card-actions class="mx-0 justify-end align-center">
                <InputsBtnPrimary :event="() => goingTo('/team')">Crear equipo de trabajo </InputsBtnPrimary>
            </v-card-actions>
        </v-card>
    </v-dialog>
</template>

<script setup>
import { useSessionStore } from '~/stores/session.store'
import { useRouter } from '#imports'
import { onMounted } from 'vue'
const sessionStore = useSessionStore()
const router = useRouter()
const oneCTD = ref(false)

const props = defineProps({
    dialog: { type: Boolean, required: true, default: false },
})
const emit = defineEmits(['closeModal'])

onMounted(() => {
    oneCTD.value = Number(sessionStore.profile?.profile?.profile_id) === 2 && sessionStore.period?.teamCount === 0
})

const goingTo = (path) => {
    oneCTD.value = false
    router.push(path)
    sessionStore.setRoute(path)
}
</script>

<style lang="scss" scoped>
.b-none {
    box-shadow: none;
    border: none;
}
</style>
