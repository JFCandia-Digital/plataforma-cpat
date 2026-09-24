<script setup>
import { Icon } from '@iconify/vue'
import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()
const props = defineProps({
    event: { type: Function },
    icon: { type: String },
    size: { type: String, default: 'small' },
})

const loading = ref(false)

const clicked = () => {
    loading.value = true
    props.event()
}
</script>

<template>
    <v-btn
        @click="clicked"
        :style="'border-radius: 50%;'"
        :disabled="loading"
        :loading="loading"
        color="c_primary"
        variant="text"
        :size="props.size"
        :icon="props.icon"
        class="pa-1"
    >
        <Icon
            v-if="props.icon"
            :width="sessionStore.size + 20"
            :height="sessionStore.size + 20"
            :icon="props.icon"
        ></Icon>
    </v-btn>
</template>

<style lang="scss">
@use './settings';

.v-btn:hover > .v-btn__overlay {
    opacity: 0;
}
</style>
