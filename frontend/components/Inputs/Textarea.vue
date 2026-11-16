<script setup>
import { useSessionStore } from '~/stores/session.store'
const sessionStore = useSessionStore()

const props = defineProps({
    name: { type: String },
    event: { type: Function },
    label: { type: String, default: '' },
    clereable: { type: Boolean, default: true },
    hideDetails: { type: Boolean, default: false },
    style: { type: String, default: 'width: 100%' },
    value: { type: String },
    disabled: { type: Boolean, default: true },
    hint: { type: String },
})

const text = ref(props.value)

const updateText = () => {
    if (text.value) {
        const textValue = text.value.replace(/(\r\n|\n|\r)/gm, ' ')
        props.event(props.name, textValue)
        return
    }
    props.event(props.name, '')
}
</script>

<template>
    <p class="label-question mb-2" :style="'var(--darkText)'">{{ label }}</p>
    <p class="label-description mb-2" :style="'var(--darkText)'">{{ hint }}</p>

    <v-textarea
        v-bind:aria-label="props.label"
        class="text-area"
        :value="text"
        :style="props.style"
        variant="outlined"
        :disabled="!props.disabled"
        :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
        v-model="text"
        @update:modelValue="updateText"
        :clearable="props.clereable"
        clear-icon="mdi:mdi-close"
    ></v-textarea>
</template>

<style lang="scss">
@use './settings';

.text-area .v-label {
    opacity: 0.9;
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

.label-question {
    font-size: 16px;
    font-weight: 700;
    line-height: 18px;
}

.label-description {
    font-size: 14px;
    font-weight: 400;
    line-height: 18px;
}
</style>
