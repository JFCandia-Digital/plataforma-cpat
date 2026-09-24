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
    labelBold: { type: Boolean, default: true },
    disabled: { type: Boolean, default: true },
    hint: { type: String },
    outerLabel: { type: Boolean, default: false },
    noDataText: { type: Boolean, default: 'No hay resultados' },

})

const selected = ref(props.value)

const updateSelected = () => {
    props.event(props.name, selected.value ? selected.value : '')
}

watch(() => props.value, (newValue) => {
    selected.value = newValue;
});
</script>

<template>
    <template v-if="outerLabel">
        <p class="label-question mb-2">{{ label }}</p>
        <p class="label-description mb-2">{{ hint }}</p>
            <v-autocomplete
                v-bind:aria-label="props.label"
                class="select"
                hide-selected
                :class="props.labelBold ? ' label-bold' : ''"
                :style="props.style"
                variant="outlined"
                :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
                v-model="selected"
                :hide-details="props.hideDetails"
                @update:modelValue="updateSelected"
                :clearable="props.clereable"
                :items="props.items.map((obj) => obj[props.columnValue])"
                menu-icon="mdi:mdi-chevron-down"
                clear-icon="mdi:mdi-close"
                :disabled="!props.disabled"
                :no-data-text="props.noDataText"
        ></v-autocomplete>
    
    </template>

    <template v-else>   
            <v-autocomplete
            class="select"
            hide-selected
            :class="props.labelBold ? ' label-bold' : ''"
            :style="props.style"
            :label="props.label"
            variant="outlined"
            :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
            v-model="selected"
            :hide-details="props.hideDetails"
            @update:modelValue="updateSelected"
            :clearable="props.clereable"
            :items="props.items.map((obj) => obj[props.columnValue])"
            menu-icon="mdi:mdi-chevron-down"
            clear-icon="mdi:mdi-close"
            :disabled="!props.disabled"
            :no-data-text="props.noDataText"
        ></v-autocomplete>
    </template>
    
 
</template>

<style lang="scss">
@use './settings';

.select .v-label {
    opacity: 0.8;
}

.select.label-bold .v-label {
    font-weight: 700;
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
