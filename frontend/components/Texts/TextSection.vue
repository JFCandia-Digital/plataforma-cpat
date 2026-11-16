<script setup>
import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()

// Color propio del texto; si se indica, reemplaza al color del tema (text-text, que usa !important).
const props = defineProps({
    color: { type: String, default: '' },
})
</script>

<template>
    <p
        :style="{ fontSize: sessionStore.size + 16 + 'px', fontWeight: 400, color: props.color || undefined }"
        class="pa-0 ma-0"
        :class="{ 'text-text': !props.color }"
    >
        <slot />
    </p>
</template>
