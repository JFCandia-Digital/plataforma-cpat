<script setup>
import { useSessionStore } from "~/stores/session.store";
const sessionStore = useSessionStore();
</script>

<template>
  <h2
    :style="'font-size: ' + (sessionStore.size + 18) + 'px; font-weight: 500'"
    class="pa-0 ma-0 text-title"
  >
    <slot />
  </h2>
</template>
