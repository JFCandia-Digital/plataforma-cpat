<script setup>
import { Icon } from '@iconify/vue'
import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()
const props = defineProps({
    event: { type: Function },
    icon: { type: String },
    other_class: { type: String },
    disabled: { type: Boolean },
})

const loading = ref(false)

const clicked = () => {
    loading.value = true
    props.event()
    setTimeout(() => (loading.value = false), 400)
}
</script>

<template>
    <v-btn
        class="btn-shadow"
        :class="props.other_class"
        @click="clicked"
        :style="'text-none; height: 40px'"
        :disabled="loading || props.disabled"
        :loading="props.disabled || loading"
        rounded="0"
        color="c_primary"
        variant="flat"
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

.btn-shadow {
    box-shadow:
        0px 3px 1px -2px rgba(0, 0, 0, 0.1),
        0px 2px 2px 0px rgba(0, 0, 0, 0.14),
        0px 1px 5px 0px rgba(0, 0, 0, 0.12);
}

.btn-shadow:hover {
    box-shadow:
        0px 2px 4px -1px rgba(0, 0, 0, 0.2),
        0px 4px 5px 0px rgba(0, 0, 0, 0.14),
        0px 1px 10px 0px rgba(0, 0, 0, 0.12);
}
</style>
