<script setup>
import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()

const props = defineProps({
    name: { type: String },
    columnName: { type: String, default: 'name' },
    columnValue: { type: String, default: 'id' },
    event: { type: Function },
    items: { type: Array, default: [] },
    label: { type: String, default: '' },
    clereable: { type: Boolean, default: true },
    hideDetails: { type: Boolean, default: false },
    style: { type: String, default: 'width: 100%' },
    value: { type: String },
    disabled: { type: Boolean, default: true },
    hint: { type: String },
    outerLabel: { type: Boolean, default: false },
    noDataText: { type: Boolean, default: 'No hay resultados' },
})

const selected = ref(props.value)

const updateSelected = () => {
    props.event(props.name, selected.value ? selected.value : '')
}
</script>

<template>
    <template v-if="outerLabel">
        <p class="label-question mb-2" :style="'var(--darkText)'">{{ label }}</p>
        <p class="label-description mb-2" :style="'var(--darkText)'">{{ hint }}</p>

        <v-autocomplete
            v-bind:aria-label="props.label"
            class="select"
            :style="props.style"
            :disabled="!props.disabled"
            variant="outlined"
            :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
            v-model="selected"
            :hide-details="props.hideDetails"
            @update:modelValue="updateSelected"
            :clearable="props.clereable"
            :items="props.items.map((obj) => obj[props.columnValue])"
            menu-icon="mdi:mdi-chevron-down"
            clear-icon="mdi:mdi-close"
            :no-data-text="props.noDataText"
        ></v-autocomplete>
    </template>
    <template v-else>
        <v-autocomplete
            class="select"
            :style="props.style"
            :label="props.label"
            :disabled="!props.disabled"
            variant="outlined"
            :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
            v-model="selected"
            :hide-details="props.hideDetails"
            @update:modelValue="updateSelected"
            :clearable="props.clereable"
            :items="props.items.map((obj) => obj[props.columnValue])"
            menu-icon="mdi:mdi-chevron-down"
            clear-icon="mdi:mdi-close"
            color="c_primary"
            base-color="darkText"
            :no-data-text="props.noDataText"
        ></v-autocomplete>
    </template>
</template>

<style lang="scss">
@use './settings';

.select .v-label {
    opacity: 0.8;
    font-weight: 400;
    font-size: 16px;
}

.v-field__outline__start,
.v-field__outline__end {
    border-radius: 0 0 0 0 !important;
}

.v-field__outline {
    --v-field-border-opacity: 1;
}
</style>
