<script setup>
import { Icon } from '@iconify/vue'
import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()
const props = defineProps({
    event: { type: Function },
    icon: { type: String },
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
        :style="'text-none; height: 40px'"
        :disabled="loading"
        :loading="loading"
        rounded="0"
        color="c_primary"
        variant="text"
    >
        <Icon
            v-if="props.icon"
            class="mr-2"
            :width="sessionStore.size + 20"
            :height="sessionStore.size + 20"
            :icon="props.icon"
        ></Icon>
        <v-card-text class="font-medium pa-0 ma-0" :style="'font-size: ' + (sessionStore.size + 16) + 'px'"
            ><u><slot /></u
        ></v-card-text>
    </v-btn>
</template>

<style lang="scss">
@use './settings';

.v-btn:hover > .v-btn__overlay {
    opacity: 0;
}
</style>
