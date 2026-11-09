<script setup>
const loadPage = ref(true)
onMounted(() => {
    setTimeout(() => (loadPage.value = false), 0)
})
</script>

<template>
    <v-container class="container d-flex flex-column bg-bgSecondary px-4 px-md-8 pa-2 pt-12 pb-6">
        <v-slide-x-transition>
            <div v-show="!loadPage">
                <slot />
            </div>
        </v-slide-x-transition>
    </v-container>
</template>

<style lang="scss">
@use './settings';

.container {
    min-width: calc(100vw - 280px) !important;
}

@media (max-width: 1280px) {
    .container {
        min-width: calc(100vw - 115px) !important;
    }
}
</style>
