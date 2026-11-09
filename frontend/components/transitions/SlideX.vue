<script setup>
const loadPage = ref(true)
onMounted(() => {
    setTimeout(() => (loadPage.value = false), 0)
})
</script>

<template>
    <v-slide-x-transition>
        <div v-show="!loadPage">
            <slot />
        </div>
    </v-slide-x-transition>
</template>
