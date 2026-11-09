<script setup>
const props = defineProps({
    items: { type: Array, default: ['Inicio'] },
})
</script>

<template>
    <nav class="inline-flex justify-between w-100">
        <UtilsBreadcrumbs :items="props.items" class="mb-4" />
        <UtilsAccessibility />
    </nav>
</template>

<style scoped>
.inline-flex {
    display: inline-flex;
}
.justify-between {
    justify-content: space-between;
}
</style>
