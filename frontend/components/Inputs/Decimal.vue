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
    outerLabel: { type: Boolean, default: false },
})

const text = ref(props.value)
const isValid = ref(true)
const errorMsg = ref('')

onMounted(() => {
    text.value = props.value
    format()
})

const updateText = () => {
    if (text.value) {
        validate()
        isValid.value && props.event(props.name, text.value)
        return
    }
    props.event(props.name, '')
    isValid.value = true
    errorMsg.value = ''
}

const validate = () => {
    const regex = /^\d+(.\d{1,4})?$/

    if (text.value.indexOf('.') === text.value.length - 1) return
    isValid.value = regex.test(text.value)
    if (!isValid.value) {
        errorMsg.value = 'El número ingresado no es válido'
        text.value = ''
    } else {
        errorMsg.value = ''
    }
}

const handleKeyDown = (event) => {
    const isDotAlreadyExists = text.value.length ? text.value.includes('.') : false
    const keyCode = event.code
    const isNumeric = /\d/.test(keyCode)
    const isBackspace = keyCode === 'Backspace'
    const isComma = keyCode === 'Period' || keyCode === 'NumpadDecimal'
    const isValidKey = isNumeric || isBackspace || (!isDotAlreadyExists && isComma)
    if (!isValidKey) {
        event.preventDefault()
    }
}

const format = () => {
    if (!text.value) return
    text.value = Number.parseFloat(text.value)
        .toFixed(2)
        .replace(/\d(?=(\d{3})+\.)/g, '$&,')
}

const removeFormat = () => {
    if (!text.value) return
    text.value = text.value.replaceAll(',', '')
}
</script>

<template>
    <template v-if="outerLabel">
        <p class="label-question mb-2" :style="'var(--darkText)'">{{ label }}</p>
        <p class="label-description mb-2" :style="'var(--darkText)'">{{ hint }}</p>

        <v-text-field
            v-bind:aria-label="props.label"
            class="text"
            :value="text"
            :error="!isValid"
            :style="props.style"
            variant="outlined"
            maxLength="15"
            v-model="text"
            :disabled="!props.disabled"
            :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
            @keydown="handleKeyDown"
            @update:modelValue="updateText"
            @blur="format"
            @focus="removeFormat"
            :clearable="props.clereable"
            clear-icon="mdi:mdi-close"
            :error-messages="errorMsg"
        ></v-text-field>
    </template>
    <template v-else>
        <v-text-field
            class="text"
            :value="text"
            :error="!isValid"
            :style="props.style"
            :label="props.label"
            variant="outlined"
            maxLength="15"
            v-model="text"
            :disabled="!props.disabled"
            :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
            @update:modelValue="updateText"
            :clearable="props.clereable"
            clear-icon="mdi:mdi-close"
            :error-messages="errorMsg"
        ></v-text-field>
    </template>
</template>

<style lang="scss">
@use './settings';

.text .v-label {
    opacity: 0.8;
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
