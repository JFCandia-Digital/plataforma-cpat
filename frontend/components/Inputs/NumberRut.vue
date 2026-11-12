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
    complete: { type: Function, default: () => {} },
})

const text = ref(props.value)
const isValid = ref(true)
const errorMsg = ref('')
const label = ref(props.label)

const updateText = () => {
    if (text.value) {
        format()
        validate()
        isValid.value && props.event(props.name, text.value.replaceAll('.', ''))
        return
    }
    props.event(props.name, '')
    isValid.value = true
    errorMsg.value = ''
}

const validate = () => {
    let value = text.value.replaceAll('.', '').toUpperCase()
    if (!/^[0-9]+[-|‐]{1}[0-9kK]{1}$/.test(value)) isValid.value = false

    const [rutSinVerificador, digitoVerificador] = value.split('-')
    let suma = 0
    let multiplicador = 2

    for (let i = rutSinVerificador.length - 1; i >= 0; i--) {
        suma += Number.parseInt(rutSinVerificador.charAt(i)) * multiplicador
        multiplicador = multiplicador === 7 ? 2 : multiplicador + 1
    }

    const resto = suma % 11
    const digitoCalculado = resto === 0 ? '0' : resto === 1 ? 'K' : (11 - resto).toString()
    isValid.value = digitoCalculado === digitoVerificador
}

const format = () => {
    text.value = text.value.replace(/[^0-9Kk]/g, '')
    if (text.value.length > 1) {
        const rutSinVerificador = text.value.slice(0, -1)
        const verificador = text.value.slice(-1)
        if (verificador.toUpperCase() === 'K') {
            text.value = rutSinVerificador.replace(/(\d)(?=(\d{3})+(?!\d))/g, '$1.') + '-K'
        } else {
            text.value = rutSinVerificador.replace(/(\d)(?=(\d{3})+(?!\d))/g, '$1.') + '-' + verificador
        }
    }
}

const isComplete = () => {
    if (isValid.value && text.value.length > 9) {
        props.complete()
    }
}
</script>

<template>
    <v-text-field
        @blur="isComplete"
        class="text"
        :value="text"
        :error="!isValid"
        :style="props.style"
        label="Rut"
        variant="outlined"
        maxLength="12"
        v-model="text"
        :disabled="!props.disabled"
        :density="!sessionStore.size ? 'compact' : sessionStore.size == 2 ? 'comfortable' : 'default'"
        @update:modelValue="updateText"
        :clearable="props.clereable"
        clear-icon="mdi:mdi-close"
        :error-messages="errorMsg"
    ></v-text-field>
</template>

<style lang="scss">
@use './settings';

.text .v-label {
    opacity: 0.8;
    font-weight: 400;
}

.v-field__outline__start,
.v-field__outline__end {
    border-radius: 0 0 0 0 !important;
}

.v-field__outline {
    --v-field-border-opacity: 1;
}
</style>
