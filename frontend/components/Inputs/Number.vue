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
    /** Se comenta validación de formato de precio para campos numericos */
    // text.value = new Intl.NumberFormat().format(props.value).replace(/,/g, '.')
})

const updateText = () => {
    if (text.value) {
        validate()
        format()
        isValid.value && props.event(props.name, text.value.replaceAll('.', ''))
        return
    }
    props.event(props.name, '')
    isValid.value = true
    errorMsg.value = ''
}

const validate = () => {
    const regex = props.outerLabel ? /^(1|[2-9.])+[0-9.]*$/ : /^[0-9.]+$/
    isValid.value = regex.test(text.value)
    if (!isValid.value) {
        errorMsg.value = 'El número ingresado no es válido'
        text.value = ''
    } else {
        errorMsg.value = ''
    }
}

const handleKeyDown = (event) => {
    const regex = props.outerLabel ? /^(1|[2-9.])+[0-9.]*$/ : /^[0-9.]+$/
    const keyCode = event.code
    const isNumeric = /\d/.test(keyCode)
    const isBackspace = keyCode === 'Backspace'
    const isValidKey = isNumeric || isBackspace || regex.test(keyCode)
    if (!isValidKey) {
        event.preventDefault()
    }
}

const format = () => {
    text.value = text.value.replace(/[^0-9.]/g, '').replace(/\D/g, '')
    text.value = new Intl.NumberFormat().format(text.value).replaceAll(',', '.')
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
