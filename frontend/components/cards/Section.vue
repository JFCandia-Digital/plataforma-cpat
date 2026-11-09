<script setup>
import { useSessionStore } from "~~/stores/session.store";
const sessionStore = useSessionStore();
</script>

<template>
  <v-card
    class="card- mb-0"
    :variant="sessionStore.theme == 'darkTheme' ? 'outlined' : 'elevated'"
  >
    <slot />
  </v-card>
</template>

<style lang="scss">
@use "./settings";

.card- {
  border-radius: 10px;
  padding: 24px !important;
}
</style>
