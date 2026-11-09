<script setup>
import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()

const props = defineProps({
    name: { type: String },
    event: { type: Function },
    items: { type: Array, default: [] },
    label: { type: String, default: '' },
    clereable: { type: Boolean, default: true },
    hideDetails: { type: Boolean, default: false },
    style: { type: String, default: 'width: 100%' },
    value: { type: String },
})

const selected = ref(props.value ? props.value : null)

const updateSelected = () => {
    props.event(props.name, selected.value ? selected.value : '')
}
</script>

<template>
    <v-select
        class="select"
        :style="props.style"
        :label="props.label"
        variant="outlined"
        :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
        v-model="selected"
        :hide-details="props.hideDetails"
        @update:modelValue="updateSelected"
        :clearable="props.clereable"
        :items="props.items"
        menu-icon="mdi:mdi-chevron-down"
        clear-icon="mdi:mdi-close"
        no-data-text="No hay registros"
    ></v-select>
</template>

<style lang="scss">
@use './settings';

.v-field__outline__start,
.v-field__outline__end {
    border-radius: 0 0 0 0 !important;
}

.v-field__outline {
    --v-field-border-opacity: 1;
}
</style>
