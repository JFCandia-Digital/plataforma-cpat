<script setup>
import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()

// Color propio del subtítulo; si se indica, reemplaza al color del tema (text-title, que usa !important).
const props = defineProps({
    color: { type: String, default: '' },
})
</script>

<template>
    <h2
        :style="{ fontSize: sessionStore.size + 18 + 'px', fontWeight: 500, color: props.color || undefined }"
        class="pa-0 ma-0"
        :class="{ 'text-title': !props.color }"
    >
        <slot />
    </h2>
</template>
