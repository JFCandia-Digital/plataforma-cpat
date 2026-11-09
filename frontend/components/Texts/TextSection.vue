<script setup>
import { useSessionStore } from "~/stores/session.store";
const sessionStore = useSessionStore();
</script>

<template>
  <p
    :style="'font-size: ' + (sessionStore.size + 16) + 'px; font-weight: 400'"
    class="pa-0 ma-0 text-text"
  >
    <slot />
  </p>
</template>
