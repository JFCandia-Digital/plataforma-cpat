<script setup>
import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()
</script>

<template>
    <div class="bg-softHighlight">
        <v-card-text
            :style="'font-size: ' + (sessionStore.size + 15) + 'px; font-weight: 400'"
            class="pa-0 ma-0 text-darkText"
        >
            <slot />
        </v-card-text>
    </div>
</template>

<style scoped>
div {
    display: inline-flex;
    width: auto;
    padding: 5px 10px;
    border-radius: 20px;
}
</style>
