<script setup>
import { useSessionStore } from "~/stores/session.store";
const sessionStore = useSessionStore();
</script>

<template>
  <v-card-text
    :style="'font-size: ' + (sessionStore.size + 16) + 'px; font-weight: 500'"
    class="pa-0 ma-0 text-text"
  >
    <slot />
  </v-card-text>
</template>
