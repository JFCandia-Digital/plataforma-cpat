<script setup>
import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()
</script>

<template>
    <h1
        :style="'font-size: ' + (sessionStore.size + 25) + 'px; font-weight: 500'"
        class="pa-0 ma-0 text-title"
    >
        <slot />
    </h1>
</template>
