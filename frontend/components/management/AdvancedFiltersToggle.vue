<script setup>
/**
 * Botón "Filtros avanzados" / "Ocultar filtros" (v-model: filtros visibles).
 */
const open = defineModel({ type: Boolean, default: false })
</script>

<template>
    <InputsBtnTerciary v-if="!open" :event="() => (open = true)" :type="'c_terciary'" :icon="'ion:filter-sharp'"
        >Filtros avanzados</InputsBtnTerciary
    >
    <InputsBtnTerciary v-else :event="() => (open = false)" :type="'c_terciary'" :icon="'material-symbols:filter-list-off'"
        >Ocultar filtros
    </InputsBtnTerciary>
</template>
