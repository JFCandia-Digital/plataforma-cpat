<script setup>
import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()
const router = useRouter()

const props = defineProps({
    item: { type: Object },
    reloadTable: { type: Function },
})

const editItem = () => {
    router.push('/management/questions/question/' + props.item?.id_pregunta)
    sessionStore.setRoute('/management/questions/question/')
}
</script>

<template>
    <v-row :style="'min-width: 70px;'">
        <v-col class="inline-flex items-center justify-center">
            <div class="inline-flex items-center">
                <InputsBtnTerciaryIcon :icon="'mdi:pencil-outline'" :event="editItem" :size="'x-small'" />
            </div>
        </v-col>
    </v-row>
</template>
